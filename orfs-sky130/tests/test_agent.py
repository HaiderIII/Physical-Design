"""Run: .venv/bin/python -m unittest tests.test_agent (no Docker, no network)"""
import json
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from agent.metrics import judge, read_metrics
from agent.models import Metrics, Parameters, Task

FIXTURES = Path(__file__).parent / "fixtures"
SLOW = FIXTURES / "gcd_sky130hd_clk2p5_metadata.json"  # real run, 2.5 ns clock, timing met
FAST = FIXTURES / "gcd_sky130hd_metadata.json"  # real run, 1.1 ns clock, timing violated
TASK = Task(design="gcd", platform="sky130hd", clock_ns=2.5, inputs={})


class ParametersTest(unittest.TestCase):
    def test_bounds_are_the_published_ones(self):
        published = json.loads((FIXTURES / "gcd_autotuner.json").read_text())
        for name in Parameters.model_fields:
            low, high = published[name]["minmax"]
            kind = {"int": int, "float": float}[published[name]["type"]]
            step = 1 if kind is int else 0.001
            for good in (low, high):
                self.assertEqual(getattr(Parameters(**{name: kind(good)}), name), good)
            for bad in (kind(low - step), kind(high + step)):
                with self.assertRaises(ValidationError, msg=f"{name}={bad}"):
                    Parameters(**{name: bad})

    def test_refuses_anything_else(self):
        for bad in ({"SDC_FILE": "/tmp/easy.sdc"}, {"clock_ns": 10.0}, {"CORE_UTILIZATION": "40"}, {"CORE_UTILIZATION": True},
                    {"CORE_UTILIZATION": 40.5}, {"PLACE_DENSITY_LB_ADDON": float("nan")}, {"PLACE_DENSITY_LB_ADDON": "0.1; rm -rf /"}):
            with self.assertRaises(ValidationError, msg=str(bad)):
                Parameters(**bad)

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
        self.assertEqual(judge(TASK, "completed", good), ("valid", []))
        fast = TASK.model_copy(update={"clock_ns": 1.1})
        self.assertEqual(judge(fast, "completed", self.measure(FAST)), ("infeasible", ["setup slack -1.245 ns"]))

    def test_unknown_is_never_zero(self):
        self.assertEqual(self.measure(drc=None).klayout_drc, None)
        for text in ("", "N/A", "-1", "0.5"):
            self.assertIsNone(self.measure(drc=text).klayout_drc, text)
        for key, name in (("finish__timing__setup__ws", "setup_ws_ns"), ("finish__timing__hold__ws", "hold_ws_ns"),
                          ("detailedroute__route__drc_errors", "router_drc"), ("finish__design__core__area", "core_area_um2")):
            for bad in (None, "N/A", "ERR", True, float("nan"), float("inf"), []):
                metrics = self.measure(**{key: bad})
                self.assertIsNone(getattr(metrics, name), f"{key}={bad}")
                self.assertEqual(judge(TASK, "completed", metrics)[0], "failed")

    def test_no_metrics_file(self):
        with tempfile.TemporaryDirectory() as folder:
            metrics = read_metrics(Path(folder))
        self.assertEqual(metrics, Metrics())
        self.assertEqual(judge(TASK, "completed", metrics)[0], "failed")

    def test_unconstrained_timing_is_unknown(self):
        self.assertIsNone(self.measure(finish__timing__setup__ws=1e30).setup_ws_ns)

    def test_rejects_drc_and_timing(self):
        cases = [({"detailedroute__route__drc_errors": 3}, "0", "3 router DRC errors"), ({}, "2", "2 KLayout DRC errors"),
                 ({"finish__timing__setup__ws": -0.001}, "0", "setup slack -0.001 ns"), ({"finish__timing__hold__ws": -0.2}, "0", "hold slack -0.2 ns")]
        for changes, drc, reason in cases:
            self.assertEqual(judge(TASK, "completed", self.measure(drc=drc, **changes)), ("infeasible", [reason]))

    def test_a_relaxed_clock_is_caught(self):
        slow = self.measure(constraints__clocks__details=["core_clock: 5.0000", "vclk_core_clock: 5.0000"])
        self.assertEqual(judge(TASK, "completed", slow)[0], "failed")
        mixed = self.measure(constraints__clocks__details=["core_clock: 2.5000", "vclk_core_clock: 5.0000"])
        self.assertIsNone(mixed.clock_ns)

    def test_good_metrics_do_not_save_a_failed_run(self):
        for outcome in ("crash", "timeout", "environment", "interrupted"):
            self.assertEqual(judge(TASK, outcome, self.measure()), ("failed", [outcome]))


if __name__ == "__main__":
    unittest.main()
