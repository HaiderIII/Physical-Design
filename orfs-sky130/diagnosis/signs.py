"""What each fault changes, next to the healthy chip at the same clock. A fault without a sign is not a case.

Usage: python3 -m diagnosis.signs            one line per chip
       python3 -m diagnosis.signs <case>     every measure of this chip that differs from the healthy one
"""
import json
import re
import sys

from diagnosis.build import OUT
from diagnosis.faults import CASES

DESIGN = {case.id: case.design for case in CASES}
COLUMNS = {  # title -> key of metadata.json
    "setup": "finish__timing__setup__ws", "hold": "finish__timing__hold__ws", "setup_cts": "cts__timing__setup__ws",
    "skew": "finish__clock__skew__setup", "slew": "finish__timing__drv__max_slew", "cap": "finish__timing__drv__max_cap",
    "drc": "detailedroute__route__drc_errors", "wire": "detailedroute__route__wirelength", "vias": "detailedroute__route__vias",
    "antenna": "detailedroute__antenna__violating__nets", "diodes": "detailedroute__antenna_diodes_count",
    "cells": "finish__design__instance__count__stdcell", "util": "finish__design__instance__utilization",
}


def read(case_id):
    folder = OUT / case_id
    log = (folder / "run.log").read_text(errors="replace") if (folder / "run.log").exists() else ""
    end = re.search(r"\n== exit (\S+)\s*$", log)
    reports = folder / "reports" / "sky130hd" / DESIGN[case_id] / "base"
    path = reports / "metadata.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    count = reports / "6_drc_count.rpt"
    errors = [line.strip() for line in log.splitlines() if re.match(r"\s*\[ERROR|Error:", line)]
    return {"exit": end[1] if end else "running" if log else "waiting", "data": data, "klayout": count.read_text().strip() if count.exists() else "-", "errors": errors}


def show(value):
    return f"{value:.4g}" if isinstance(value, float) else "-" if value is None else str(value)


def table():
    print(f"{'case':13} {'exit':>7} " + " ".join(f"{t:>9}" for t in COLUMNS) + "   klayout  error")
    for case in CASES:
        run = read(case.id)
        print(f"{case.id:13} {run['exit']:>7} " + " ".join(f"{show(run['data'].get(k)):>9}" for k in COLUMNS.values())
              + f"   {run['klayout']:>7}  {(run['errors'] or [''])[0][:110]}")


def differences(case_id):
    healthy, chip = read("healthy-a" if DESIGN[case_id] == "gcd" else case_id.split("-")[0] + "-healthy-a")["data"], read(case_id)["data"]
    for key in sorted(set(healthy) | set(chip)):
        a, b = healthy.get(key), chip.get(key)
        if a != b and not re.search(r"runtime|cpu|mem|time__|__version|date|uuid", key):
            print(f"{key}: {show(a)} -> {show(b)}")


if __name__ == "__main__":
    differences(sys.argv[1]) if len(sys.argv) > 1 else table()
