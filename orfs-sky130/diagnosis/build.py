"""Build the chips of diagnosis/faults.py, a few at a time.

Usage: python3 -m diagnosis.build [case or design ...]      every case without a result, or the ones named
Results: runs/diagnosis/<case>/{logs,reports,results,objects}, log in runs/diagnosis/<case>/run.log
A flow that stops with an error is a result too: its log says why, and the end of run.log says "exit".
Separate from the trials of agent/: other container names, no trial number, nothing in runs/trials.jsonl.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from diagnosis.faults import CASES

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "diagnosis"
AT_ONCE, CPUS, MEMORY, LIMIT_S = 3, 2, "3g", 3600
DIGEST = re.search(r'^image_digest="(.+)"', (ROOT / "scripts" / "run_orfs.sh").read_text(), re.M)[1]

SCRIPT = """
set -euo pipefail
. /OpenROAD-flow-scripts/env.sh > /dev/null
export WORK_HOME=/work
cd "$FLOW_HOME"
sdc=designs/sky130hd/$DESIGN/constraint.sdc
[ "$(grep -cE '^set clk_period [0-9.]+$' $sdc)" = 1 ]
sed -E "s/^set clk_period [0-9.]+$/set clk_period $CLOCK/" $sdc > /tmp/clock.sdc
if [ "$DESIGN" = riscv32i ]; then  # published fault: "lappend $non_clock_inputs" never fills the list of inputs
    [ "$(grep -cF 'lappend $non_clock_inputs $input' /tmp/clock.sdc)" = 1 ]
    sed -i 's/lappend \\$non_clock_inputs/lappend non_clock_inputs/' /tmp/clock.sdc
fi
if [ -n "$DROP" ]; then
    awk -v drop="$DROP" 'index($0, drop) != 1' /tmp/clock.sdc > /work/constraint.sdc
    [ "$(($(wc -l < /tmp/clock.sdc) - $(wc -l < /work/constraint.sdc)))" = 1 ]
else
    cp /tmp/clock.sdc /work/constraint.sdc
fi
args=(DESIGN_CONFIG=./designs/sky130hd/$DESIGN/config.mk SDC_FILE=/work/constraint.sdc NUM_CORES=$CORES "$@")
make "${args[@]}"
make "${args[@]}" drc
make "${args[@]}" metadata-generate
"""


def build(case):
    folder = OUT / case.id
    folder.mkdir(parents=True, exist_ok=True)
    command = ["docker", "run", "--rm", "--init", "--name", f"orfs_diag_{case.id}", "--network", "none", "--platform", "linux/amd64",
               "--cpus", str(CPUS), "--memory", MEMORY, "--memory-swap", MEMORY, "--user", f"{os.getuid()}:{os.getgid()}",
               "-e", "HOME=/tmp", "-e", f"CLOCK={case.clock_ns}", "-e", f"DESIGN={case.design}", "-e", f"DROP={case.drop_sdc}", "-e", f"CORES={CPUS}",
               "-v", f"{folder}:/work", f"openroad/orfs@{DIGEST}", "bash", "-c", SCRIPT, "run",
               *(f"{k}={v}" for k, v in case.settings.items())]
    with open(folder / "run.log", "w") as log:
        try:
            code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=LIMIT_S).returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "stop", f"orfs_diag_{case.id}"], capture_output=True)
            code = "timeout"
        log.write(f"\n== exit {code}\n")
    print(case.id, "exit", code, flush=True)


def done(case):
    log = OUT / case.id / "run.log"
    return log.exists() and "\n== exit " in log.read_text(errors="replace")[-200:]


def main(names):
    unknown = set(names) - {c.id for c in CASES} - {c.design for c in CASES}
    if unknown:
        sys.exit(f"unknown case: {', '.join(sorted(unknown))}")
    todo = [c for c in CASES if c.id in names or ((not names or c.design in names) and not done(c))]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(build, todo))


if __name__ == "__main__":
    main(sys.argv[1:])
