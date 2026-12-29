"""Runs one trial at a time and writes it in the log, whatever happens."""
import datetime
import fcntl
import os
import signal
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from agent.log import Log
from agent.metrics import judge, read_metrics
from agent.models import Metrics, Parameters, Record, Task

PROJECT = Path(__file__).resolve().parent.parent
CONTAINER = "orfs_sky130"  # name set by run_orfs.sh


class Busy(Exception):
    """Another trial is running."""


class Bench:
    def __init__(self, task: Task, runs: Path = PROJECT / "runs", script: Path = PROJECT / "scripts" / "run_orfs.sh", grace: float = 20.0):
        self.task, self.runs, self.script = task, Path(runs).resolve(), Path(script)
        self.log = Log(self.runs / "trials.jsonl")
        self.grace = grace  # seconds left to a stopped container before the script is killed

    @contextmanager
    def _alone(self):
        self.runs.mkdir(parents=True, exist_ok=True)
        with open(self.runs / ".trial.lock", "w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Busy("another trial is running, wait for it to end") from None
            yield

    def _folder(self, kind: str, variant: str) -> Path:
        return self.runs / kind / self.task.platform / self.task.design / variant

    def _next_name(self, records) -> str:
        """A name never used, neither in the log nor in a folder left by a power cut."""
        n = max([int(r.trial[1:]) for r in records], default=0) + 1
        while any(self._folder(kind, f"t{n:04d}").exists() for kind in ("logs", "objects", "reports", "results")):
            n += 1
        return f"t{n:04d}"

    def _stop_container(self, trial: str) -> None:
        """Kills the container of this trial only, never another one."""
        try:
            found = subprocess.run(["docker", "ps", "-q", "--filter", f"name=^{CONTAINER}$", "--filter", f"label=orfs.variant={trial}"],
                                   capture_output=True, text=True, timeout=30).stdout.split()
            if found:
                subprocess.run(["docker", "kill", *found], capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            pass  # no Docker here: only the script has to be stopped

    def _stop(self, process, trial: str) -> None:
        # The container may be starting: try again until the script ends.
        deadline = time.monotonic() + self.grace
        while process.poll() is None and time.monotonic() < deadline:
            self._stop_container(trial)
            try:
                process.wait(1)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.killpg(process.pid, signal.SIGKILL)  # what is left of the script and its children
        except ProcessLookupError:
            pass
        process.wait()
        self._stop_container(trial)

    def _launch(self, trial: str, parameters: Parameters, timeout: float) -> tuple[str, list[str], BaseException | None]:
        command = [str(self.script), self.task.design, f"{self.task.clock_for(parameters):g}", trial, *parameters.make_args()]
        env = {**os.environ, "ORFS_RUNS_DIR": str(self.runs)}
        with tempfile.TemporaryFile("w+", errors="replace") as said:
            process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=said, start_new_session=True)
            try:
                code = process.wait(timeout)
            except subprocess.TimeoutExpired:
                self._stop(process, trial)
                return "timeout", [], None
            except BaseException as stop:  # Ctrl+C: stop the container, log the trial, then leave
                self._stop(process, trial)
                return "interrupted", [], stop
            said.seek(0)
            errors = [line.strip()[:300] for line in said if "error" in line.lower()][:3]
        # 2: the script refused its arguments, 3: the machine was not ready.
        return {0: "completed", 2: "environment", 3: "environment"}.get(code, "crash"), errors if code else [], None

    def _inputs(self, trial: str) -> dict[str, str]:
        try:
            lines = (self._folder("reports", trial) / "inputs.txt").read_text().splitlines()
        except OSError:
            return {}
        return dict(line.split(" ", 1) for line in lines if " " in line)

    def run(self, parameters: Parameters, entrant: str, timeout: float | None = None, **llm) -> Record:
        """One trial, stopped after the time given by the task. Raises Busy or LogError before starting; otherwise it is always logged."""
        if type(parameters) is not self.task.space:
            raise ValueError(f"this task takes {self.task.space.__name__}, not {type(parameters).__name__}")
        with self._alone():
            trial = self._next_name(self.log.records())
            started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            clock = time.monotonic()
            outcome, errors, stop = self._launch(trial, parameters, timeout or self.task.timeout_s)
            seconds = round(time.monotonic() - clock, 1)
            metrics = read_metrics(self._folder("reports", trial)) if outcome == "completed" else Metrics()
            verdict, reasons = judge(self.task.clock_for(parameters), outcome, metrics)
            reasons += errors
            inputs = self._inputs(trial)
            image = inputs.pop("image", None)
            expected = self.task.inputs_for(parameters)
            if outcome == "completed" and inputs != expected:
                changed = sorted(k for k in inputs.keys() | expected.keys() if inputs.get(k) != expected.get(k))
                verdict, reasons = "failed", ["inputs differ from the task: " + ", ".join(changed)]
            record = Record(trial=trial, entrant=entrant, started=started, seconds=seconds, task=self.task, parameters=parameters,
                            outcome=outcome, verdict=verdict, reasons=reasons, metrics=metrics, image=image, **llm)
            self.log.add(record)
        if stop is not None:
            raise stop
        return record
