"""Reads the measures of a run and gives the verdict of docs/plan.md.

A measure that is absent, not a number, or impossible becomes None: unknown, never 0.
"""
import json
import math
import re
from pathlib import Path

from agent.models import Metrics

# our name -> key in the ORFS metadata.json (checked in tests/fixtures)
KEYS = {
    "setup_ws_ns": "finish__timing__setup__ws",
    "setup_tns_ns": "finish__timing__setup__tns",
    "hold_ws_ns": "finish__timing__hold__ws",
    "router_drc": "detailedroute__route__drc_errors",
    "core_area_um2": "finish__design__core__area",
    "cell_area_um2": "finish__design__instance__area__stdcell",
    "utilization": "finish__design__instance__utilization__stdcell",
    "power_w": "finish__power__total",
    "fmax_hz": "finish__timing__fmax",
    "wirelength_um": "detailedroute__route__wirelength",
}
COUNTS = {"router_drc"}
SIGNED = {"setup_ws_ns", "setup_tns_ns", "hold_ws_ns"}
ZERO_ALLOWED = {"router_drc", "wirelength_um"}
# OpenSTA writes about 1e30 when no path is constrained. That is not a good slack.
LIMIT_NS = 1e6
# Without these, nothing can be concluded.
REQUIRED = {"setup_ws_ns": "setup slack", "hold_ws_ns": "hold slack", "router_drc": "router DRC count",
            "klayout_drc": "KLayout DRC count", "core_area_um2": "core area", "clock_ns": "clock period"}


def number(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None  # ORFS writes "N/A" or "ERR" when a tag is not found
    if name in SIGNED:
        return float(value) if abs(value) < LIMIT_NS else None
    if value < 0 or (value == 0 and name not in ZERO_ALLOWED):
        return None
    if name in COUNTS:
        return int(value) if value == int(value) else None
    return float(value)


def read_json(path):
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def clock_of(data):
    """The period OpenSTA really used, for every clock. Unknown if they differ."""
    details = data.get("constraints__clocks__details")
    found = [re.fullmatch(r"\S+: (\d+(?:\.\d+)?)", str(d)) for d in details] if isinstance(details, list) else []
    periods = {float(m[1]) if m else None for m in found}
    return periods.pop() if len(periods) == 1 and None not in periods and 0.0 not in periods else None


def read_metrics(reports: Path) -> Metrics:
    """`reports` is runs/reports/<platform>/<design>/<variant>."""
    data = read_json(reports / "metadata.json")
    values = {name: number(name, data.get(key)) for name, key in KEYS.items()}
    try:
        count = (reports / "6_drc_count.rpt").read_text().strip()
    except OSError:
        count = ""
    return Metrics(**values, klayout_drc=int(count) if re.fullmatch(r"\d+", count, re.ASCII) else None, clock_ns=clock_of(data))


def judge(clock_ns: float, outcome: str, metrics: Metrics) -> tuple[str, list[str]]:
    """The verdict and its reasons. Never depends on who proposed the settings."""
    if outcome != "completed":
        return "failed", [outcome]
    missing = [label for name, label in REQUIRED.items() if getattr(metrics, name) is None]
    if missing:
        return "failed", [f"unknown {label}" for label in missing]
    if abs(metrics.clock_ns - clock_ns) > 1e-4:
        return "failed", [f"clock is {metrics.clock_ns:g} ns, the trial asked for {clock_ns:g} ns"]
    reasons = []
    if metrics.setup_ws_ns < 0:
        reasons.append(f"setup slack {metrics.setup_ws_ns:.4g} ns")
    if metrics.hold_ws_ns < 0:
        reasons.append(f"hold slack {metrics.hold_ws_ns:.4g} ns")
    if metrics.router_drc:
        reasons.append(f"{metrics.router_drc} router DRC errors")
    if metrics.klayout_drc:
        reasons.append(f"{metrics.klayout_drc} KLayout DRC errors")
    return ("infeasible", reasons) if reasons else ("valid", [])


def score(record) -> float | None:
    """Smaller is better: core area, or clock period. Only a valid run has a score.

    The period is the one that was asked for and met. "Period minus slack" is not used: input
    and output delays follow the clock, so a faster clock would not leave that slack.
    """
    if record.verdict != "valid":
        return None
    return record.metrics.core_area_um2 if record.task.goal == "area" else record.metrics.clock_ns
