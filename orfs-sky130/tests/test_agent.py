"""Run: .venv/bin/python -m unittest tests.test_agent (no Docker, no network)"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from pydantic import ValidationError

from agent.bisection import bisect
from agent.log import Log, LogError
from agent.metrics import judge, read_metrics, score
from agent.models import Metrics, Parameters, SpeedParameters, Task
from agent.random_search import draw, search
from agent.runner import Bench, Busy
from agent.tasks import GCD, GCD_SPEED
from agent.tpe_search import STARTUP, loss, next_parameters, tpe_search

FIXTURES = Path(__file__).parent / "fixtures"
SLOW = FIXTURES / "gcd_sky130hd_clk2p5_metadata.json"  # real run, 2.5 ns clock, timing met
FAST = FIXTURES / "gcd_sky130hd_metadata.json"  # real run, 1.1 ns clock, timing violated


class ParametersTest(unittest.TestCase):
    def test_bounds_are_the_published_ones(self):
        published = json.loads((FIXTURES / "gcd_autotuner.json").read_text())
        for name in SpeedParameters.model_fields:
            setting = published["_SDC_CLK_PERIOD" if name == "clock_ns" else name]
            low, high = setting["minmax"]
            kind = {"int": int, "float": float}[setting["type"]]
            step = 1 if kind is int else 0.001
            for good in (low, high):
                self.assertEqual(getattr(SpeedParameters(**{"clock_ns": 2.0, name: kind(good)}), name), good)
            for bad in (kind(low - step), kind(high + step)):
                with self.assertRaises(ValidationError, msg=f"{name}={bad}"):
                    SpeedParameters(**{"clock_ns": 2.0, name: bad})

    def test_refuses_anything_else(self):
        for bad in ({"SDC_FILE": "/tmp/easy.sdc"}, {"clock_ns": 10.0}, {"CORE_UTILIZATION": "40"}, {"CORE_UTILIZATION": True},
                    {"CORE_UTILIZATION": 40.5}, {"PLACE_DENSITY_LB_ADDON": float("nan")}, {"PLACE_DENSITY_LB_ADDON": "0.1; rm -rf /"}):
            with self.assertRaises(ValidationError, msg=str(bad)):
                Parameters(**bad)

    def test_a_task_is_complete(self):
        for bad in ({}, {"goal": "speed"}, {"goal": "speed", "clock_ns": 2.5, "sdc_template": "x"}):
            with self.assertRaises(ValidationError, msg=str(bad)):
                Task(design="gcd", platform="sky130hd", inputs={}, **bad)

    def test_cannot_change_after_validation(self):
        with self.assertRaises(ValidationError):
            Parameters(CORE_UTILIZATION=40).CORE_UTILIZATION = 99

    def test_only_chosen_settings_reach_make(self):
        self.assertEqual(Parameters().make_args(), [])
        self.assertEqual(Parameters(CORE_UTILIZATION=40, PLACE_DENSITY_LB_ADDON=0.0).make_args(), ["CORE_UTILIZATION=40", "PLACE_DENSITY_LB_ADDON=0.0"])


class VerdictTest(unittest.TestCase):
    def measure(self, source=SLOW, drc="0\n", **changes):
        """Metrics read from a real metadata.json, after the given changes. None removes the key."""
        data = json.loads(source.read_text())
        for key, value in changes.items():
            data[key] = value
            if value is None:
                del data[key]
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "metadata.json").write_text(json.dumps(data))
            if drc is not None:
                (Path(folder) / "6_drc_count.rpt").write_text(drc)
            return read_metrics(Path(folder))

    def test_real_runs(self):
        good = self.measure()
        self.assertEqual((good.core_area_um2, good.clock_ns, good.router_drc, good.klayout_drc), (5885.64, 2.5, 0, 0))
        self.assertEqual(judge(2.5, "completed", good), ("valid", []))
        self.assertEqual(judge(1.1, "completed", self.measure(FAST)), ("infeasible", ["setup slack -1.245 ns"]))

    def test_unknown_is_never_zero(self):
        self.assertEqual(self.measure(drc=None).klayout_drc, None)
        for text in ("", "N/A", "-1", "0.5"):
            self.assertIsNone(self.measure(drc=text).klayout_drc, text)
        for key, name in (("finish__timing__setup__ws", "setup_ws_ns"), ("finish__timing__hold__ws", "hold_ws_ns"),
                          ("detailedroute__route__drc_errors", "router_drc"), ("finish__design__core__area", "core_area_um2")):
            for bad in (None, "N/A", "ERR", True, float("nan"), float("inf"), []):
                metrics = self.measure(**{key: bad})
                self.assertIsNone(getattr(metrics, name), f"{key}={bad}")
                self.assertEqual(judge(2.5, "completed", metrics)[0], "failed")

    def test_no_metrics_file(self):
        with tempfile.TemporaryDirectory() as folder:
            metrics = read_metrics(Path(folder))
        self.assertEqual(metrics, Metrics())
        self.assertEqual(judge(2.5, "completed", metrics)[0], "failed")

    def test_unconstrained_timing_is_unknown(self):
        self.assertIsNone(self.measure(finish__timing__setup__ws=1e30).setup_ws_ns)

    def test_rejects_drc_and_timing(self):
        cases = [({"detailedroute__route__drc_errors": 3}, "0", "3 router DRC errors"), ({}, "2", "2 KLayout DRC errors"),
                 ({"finish__timing__setup__ws": -0.001}, "0", "setup slack -0.001 ns"), ({"finish__timing__hold__ws": -0.2}, "0", "hold slack -0.2 ns")]
        for changes, drc, reason in cases:
            self.assertEqual(judge(2.5, "completed", self.measure(drc=drc, **changes)), ("infeasible", [reason]))

    def test_a_relaxed_clock_is_caught(self):
        slow = self.measure(constraints__clocks__details=["core_clock: 5.0000", "vclk_core_clock: 5.0000"])
        self.assertEqual(judge(2.5, "completed", slow)[0], "failed")
        mixed = self.measure(constraints__clocks__details=["core_clock: 2.5000", "vclk_core_clock: 5.0000"])
        self.assertIsNone(mixed.clock_ns)

    def test_good_metrics_do_not_save_a_failed_run(self):
        for outcome in ("crash", "timeout", "environment", "interrupted"):
            self.assertEqual(judge(2.5, outcome, self.measure()), ("failed", [outcome]))


class BenchTest(unittest.TestCase):
    """The real runner and log, with tests/fake_orfs.py in place of the flow."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.runs = Path(folder.name)
        (self.runs / "task_inputs.json").write_text(json.dumps(GCD.inputs))
        self.bench = Bench(GCD, self.runs, Path(__file__).parent / "fake_orfs.py", grace=1.0)

    def wait_for_flow(self):
        deadline = time.monotonic() + 10
        while not (self.runs / "child.pid").exists():
            self.assertLess(time.monotonic(), deadline, "the fake flow never started")
            time.sleep(0.05)

    def run_fake(self, mode, timeout=20.0, parameters=Parameters()):
        with mock.patch.dict(os.environ, FAKE_ORFS=mode):
            return self.bench.run(parameters, "test", timeout)

    def test_good_run(self):
        record = self.run_fake("ok", parameters=Parameters(CORE_UTILIZATION=40))
        self.assertEqual((record.trial, record.outcome, record.verdict, record.reasons), ("t0001", "completed", "valid", []))
        self.assertEqual(score(record), 5885.64)
        self.assertEqual(self.bench.log.records(), [record])
        arguments = json.loads((self.runs / "arguments.json").read_text())
        self.assertEqual(arguments, ["gcd", "2.5", "t0001", "CORE_UTILIZATION=40"])

    def test_every_failure_is_logged_and_never_scored(self):
        expected = {
            "crash": ("crash", "failed", "crash"),
            "not_ready": ("environment", "failed", "environment"),
            "no_metrics": ("completed", "failed", "unknown setup slack"),
            "missing_hold": ("completed", "failed", "unknown hold slack"),
            "no_drc_count": ("completed", "failed", "unknown KLayout DRC count"),
            "drc": ("completed", "infeasible", "4 KLayout DRC errors"),
            "late": ("completed", "infeasible", "setup slack -0.05 ns"),
            "easy_clock": ("completed", "failed", "clock is 5 ns, the trial asked for 2.5 ns"),
            "other_rtl": ("completed", "failed", "inputs differ from the task: rtl"),
        }
        for mode, (outcome, verdict, reason) in expected.items():
            with self.subTest(mode):
                record = self.run_fake(mode)
                self.assertEqual((record.outcome, record.verdict, record.reasons[0]), (outcome, verdict, reason))
                self.assertIsNone(score(record))
        log = self.bench.log.records()
        self.assertEqual([r.trial for r in log], [f"t{n:04d}" for n in range(1, len(expected) + 1)])
        self.assertIn("ERROR: the placer gave up", log[0].reasons)

    def test_timeout_kills_the_flow(self):
        start = time.monotonic()
        record = self.run_fake("hang", timeout=1.0)
        self.assertLess(time.monotonic() - start, 30)
        self.assertEqual((record.outcome, record.verdict), ("timeout", "failed"))
        child = int((self.runs / "child.pid").read_text())
        with self.assertRaises(ProcessLookupError):
            for _ in range(50):  # the system may take a moment to remove it
                os.kill(child, 0)
                time.sleep(0.1)

    def test_one_trial_at_a_time(self):
        thread = threading.Thread(target=self.run_fake, args=("hang", 3.0))
        thread.start()
        self.wait_for_flow()
        with self.assertRaises(Busy):
            Bench(GCD, self.runs, self.bench.script).run(Parameters(), "second")
        thread.join()
        self.assertEqual(len(self.bench.log.records()), 1)

    def test_ctrl_c_is_logged(self):
        code = f"from pathlib import Path; from agent.runner import Bench; from agent.models import Parameters; from agent.tasks import GCD; Bench(GCD, Path({str(self.runs)!r}), Path({str(self.bench.script)!r}), grace=1.0).run(Parameters(), 'test')"
        process = subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "FAKE_ORFS": "hang"}, stderr=subprocess.DEVNULL, cwd=Path(__file__).parent.parent)
        self.wait_for_flow()
        process.send_signal(signal.SIGINT)
        self.assertNotEqual(process.wait(30), 0)
        self.assertEqual([r.outcome for r in self.bench.log.records()], ["interrupted"])

    def test_random_search_goes_on_after_a_stop(self):
        def play(mode, count):
            with mock.patch.dict(os.environ, FAKE_ORFS=mode):
                search(self.bench, 7, count, lambda record: None)
        play("crash", 2)  # a crash uses the budget: these settings were tried
        with self.assertRaises(RuntimeError):
            play("not_ready", 4)  # this one does not
        play("ok", 4)
        play("ok", 4)  # nothing left to do
        counted = [r.parameters for r in self.bench.log.records() if r.outcome != "environment"]
        self.assertEqual(counted, draw(7, 4))
        self.assertEqual(len(self.bench.log.records()), 5)

    def test_random_draw_is_repeatable(self):
        self.assertEqual(draw(1, 20)[:5], draw(1, 5))
        self.assertNotEqual(draw(1, 5), draw(2, 5))
        many = draw(3, 2000)
        self.assertEqual({p.CORE_UTILIZATION for p in many}, set(range(20, 51)))
        self.assertGreater(max(p.PLACE_DENSITY_LB_ADDON for p in many), 0.19)

    def test_speed_task(self):
        bench = Bench(GCD_SPEED, self.runs, self.bench.script, grace=1.0)
        def play(clock, mode="ok", read=None):
            asked = SpeedParameters(clock_ns=clock, CORE_UTILIZATION=40)
            (self.runs / "task_inputs.json").write_text(json.dumps(GCD_SPEED.inputs_for(read or asked)))
            with mock.patch.dict(os.environ, FAKE_ORFS=mode):
                return bench.run(asked, "test")
        fast, slow, late = play(2.345), play(3.1), play(1.0, "late")
        self.assertEqual(json.loads((self.runs / "arguments.json").read_text()), ["gcd", "1", "t0003", "CORE_UTILIZATION=40"])
        self.assertEqual([(r.verdict, score(r)) for r in (fast, slow, late)], [("valid", 2.345), ("valid", 3.1), ("infeasible", None)])
        # Asking for a fast clock and running a slow one is caught twice: by the timing tool and by the hash of the SDC.
        self.assertEqual(play(2.0, "easy_clock").reasons, ["clock is 5 ns, the trial asked for 2 ns"])
        self.assertEqual(play(2.0, read=SpeedParameters(clock_ns=4.0)).reasons, ["inputs differ from the task: sdc"])
        self.assertEqual(self.bench.log.records()[0], fast)  # the clock survives the log
        self.assertIs(type(self.bench.log.records()[0].parameters), SpeedParameters)

    def test_a_task_refuses_the_settings_of_the_other(self):
        for bench, wrong in ((self.bench, SpeedParameters(clock_ns=5.0)), (Bench(GCD_SPEED, self.runs, self.bench.script), Parameters())):
            with self.assertRaises(ValueError):
                bench.run(wrong, "test")
        self.assertEqual(self.bench.log.records(), [])

    def test_the_published_sdc_gives_the_known_hash(self):
        self.assertEqual(GCD_SPEED.inputs_for(SpeedParameters(clock_ns=2.5)), GCD.inputs)

    def test_random_search_counts_each_task_apart(self):
        with mock.patch.dict(os.environ, FAKE_ORFS="crash"):
            search(self.bench, 1, 2, lambda record: None)
            search(Bench(GCD_SPEED, self.runs, self.bench.script), 1, 2, lambda record: None)
        self.assertEqual([r.parameters for r in self.bench.log.records()], draw(1, 2) + draw(1, 2, SpeedParameters))

    def test_bisection_closes_in_on_the_limit(self):
        bench, limit = Bench(GCD_SPEED, self.runs, self.bench.script), 2.4
        def play(count, stop_at=None):
            real = bench.run
            def run(parameters, entrant):
                (self.runs / "task_inputs.json").write_text(json.dumps(GCD_SPEED.inputs_for(parameters)))
                mode = "not_ready" if len(bench.log.records()) == stop_at else "ok" if parameters.clock_ns >= limit else "late"
                with mock.patch.dict(os.environ, FAKE_ORFS=mode):
                    return real(parameters, entrant)
            with mock.patch.object(bench, "run", run):
                bisect(bench, count, lambda record: None)
        play(3)
        with self.assertRaises(RuntimeError):
            play(20, stop_at=3)  # the machine is not ready: this trial does not count
        play(20)
        play(20)  # nothing left to do
        records = [r for r in bench.log.records() if r.outcome != "environment"]
        self.assertEqual([r.parameters.clock_ns for r in records[:4]], [2.9, 1.85, 2.375, 2.637])
        self.assertLessEqual(len(records), 13)
        self.assertEqual(min(r.parameters.clock_ns for r in records if r.verdict == "valid"), limit)
        self.assertEqual({tuple(r.parameters.make_args()) for r in records}, {()})  # only the clock moves

    def test_tpe_learns_and_can_be_replayed(self):
        bench, limit = Bench(GCD_SPEED, self.runs, self.bench.script), 2.4
        def go(count, crash_at=None):
            real = bench.run
            def run(parameters, entrant):
                (self.runs / "task_inputs.json").write_text(json.dumps(GCD_SPEED.inputs_for(parameters)))
                mode = "crash" if len(bench.log.records()) == crash_at else "ok" if parameters.clock_ns >= limit else "late"
                with mock.patch.dict(os.environ, FAKE_ORFS=mode):
                    return real(parameters, entrant)
            with mock.patch.object(bench, "run", run):
                tpe_search(bench, 1, count, lambda record: None)
        go(4)
        go(20, crash_at=6)  # goes on where it stopped, and a crash does not stop it
        records = bench.log.records()
        self.assertEqual(len(records), 20)
        self.assertEqual(records[-1].parameters, next_parameters(records[:-1], 1, SpeedParameters))
        # It uses the answers: another verdict on the first trials changes what comes after the start.
        others = [r.model_copy(update={"verdict": "failed"}) if r.verdict == "valid" else r for r in records[:STARTUP]]
        self.assertNotEqual(next_parameters(others, 1, SpeedParameters), records[STARTUP].parameters)
        self.assertNotEqual(next_parameters([], 1, SpeedParameters), next_parameters([], 2, SpeedParameters))
        valid = [loss(r) for r in records if r.verdict == "valid"]
        self.assertLess(max(valid), min(loss(r) for r in records if r.verdict != "valid"))
        with self.assertRaises(RuntimeError):
            next_parameters(records[1:3], 1, SpeedParameters)  # a trial is missing

    def test_clock_searches_need_a_free_clock(self):
        with self.assertRaises(RuntimeError):
            tpe_search(self.bench, 1, 5)
        with self.assertRaises(RuntimeError):
            bisect(self.bench, 5)
        self.assertEqual(self.bench.log.records(), [])

    def test_a_folder_left_by_a_power_cut_is_kept(self):
        left = self.runs / "logs" / "sky130hd" / "gcd" / "t0001"
        left.mkdir(parents=True)
        self.assertEqual(self.run_fake("ok").trial, "t0002")
        self.assertEqual(list(left.iterdir()), [])

    def test_a_changed_log_is_refused(self):
        for mode in ("ok", "crash", "late"):
            self.run_fake(mode)
        path = self.bench.log.path
        good = path.read_bytes()
        lines = good.splitlines(keepends=True)
        for name, bad in {"first line removed": b"".join(lines[1:]), "middle line removed": lines[0] + lines[2], "failure hidden": good.replace(b'"crash"', b'"completed"'),
                          "lines swapped": lines[1] + lines[0] + lines[2], "last line cut": good[:-5]}.items():
            with self.subTest(name):
                path.write_bytes(bad)
                with self.assertRaises(LogError):
                    self.run_fake("ok")
                self.assertEqual(path.read_bytes(), bad)
        path.write_bytes(good)
        self.assertEqual(len(Log(path).records()), 3)


if __name__ == "__main__":
    unittest.main()
