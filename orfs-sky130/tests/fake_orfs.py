#!/usr/bin/env python3
"""Stands in for scripts/run_orfs.sh in the tests: same arguments, same output files.

FAKE_ORFS chooses what happens. The metrics come from a real run. Standard library
only: it runs with the Python of the system, like the real script.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

mode = os.environ["FAKE_ORFS"]
runs = Path(os.environ["ORFS_RUNS_DIR"])
design, clock, variant = sys.argv[1:4]
(runs / "arguments.json").write_text(json.dumps(sys.argv[1:]))
if mode == "not_ready":
    print("ERROR: Docker is not running.", file=sys.stderr)
    sys.exit(3)
for kind in ("logs", "objects", "reports", "results"):
    (runs / kind / "sky130hd" / design / variant).mkdir(parents=True)  # fails if the trial exists
reports = runs / "reports" / "sky130hd" / design / variant
inputs = {"image": "openroad/orfs@sha256:fake", **json.loads((runs / "task_inputs.json").read_text()), **({"rtl": "0" * 64} if mode == "other_rtl" else {})}
(reports / "inputs.txt").write_text("".join(f"{k} {v}\n" for k, v in inputs.items()))
if mode == "crash":
    print("ERROR: the placer gave up", file=sys.stderr)
    sys.exit(1)
if mode == "hang":
    child = subprocess.Popen(["sleep", "600"])
    (runs / "child.tmp").write_text(str(child.pid))
    (runs / "child.tmp").rename(runs / "child.pid")
    child.wait()

data = json.loads((Path(__file__).parent / "fixtures" / "gcd_sky130hd_clk2p5_metadata.json").read_text())
if mode == "missing_hold":
    del data["finish__timing__hold__ws"]
if mode == "late":
    data["finish__timing__setup__ws"] = -0.05
data["constraints__clocks__details"] = [f"core_clock: {float(clock):.4f}", f"vclk_core_clock: {float(clock):.4f}"]
if mode == "easy_clock":
    data["constraints__clocks__details"] = ["core_clock: 5.0000", "vclk_core_clock: 5.0000"]
if mode != "no_metrics":
    (reports / "metadata.json").write_text(json.dumps(data))
if mode != "no_drc_count":
    (reports / "6_drc_count.rpt").write_text("4\n" if mode == "drc" else "0\n")
