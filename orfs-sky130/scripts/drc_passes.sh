#!/usr/bin/env bash
# Where were the DRC errors after each pass of the detailed router?
#
# Usage: scripts/drc_passes.sh <design> <variant> [variant ...]
#
# A finished run only keeps its final report, usually empty. This routes a copy again with
# one report per pass, and checks that the count of every pass and the routed wires are
# the same as in the real run. runs/ is mounted read-only; the reports go to
# runs/drc_passes/<design>/<variant>/. About 20 s per variant for gcd.
# 5_route_drc.rpt-1.rpt is the state after the second pass: the router writes no report
# for the first one, only its count (iter:0 in 5_2_route.json).
set -euo pipefail

if [ $# -lt 2 ]; then
    echo "Usage: $0 <design> <variant> [variant ...]" >&2
    exit 2
fi
design="$1"
shift
platform="sky130hd"
project_dir="$(cd "$(dirname "$0")/.." && pwd)"
runs_dir="${project_dir}/runs"
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' "${project_dir}/scripts/run_orfs.sh")"
if [ -n "$(docker ps -q --filter 'name=^orfs_sky130$')" ]; then
    echo "ERROR: a run is in progress, wait for it to end." >&2
    exit 3
fi

container_script='
set -euo pipefail
. /OpenROAD-flow-scripts/env.sh > /dev/null
export WORK_HOME=/tmp/work
base="$PLATFORM/$DESIGN/$VARIANT"
for kind in logs objects reports results; do mkdir -p "$WORK_HOME/$kind/$base"; done
cp "/runs/results/$base"/5_1_grt.{odb,sdc} "$WORK_HOME/results/$base/"
cd "$FLOW_HOME"
# The options of the run itself, with a report after every pass instead of every fifth one.
options="$(sed -n "s/^detailed_route .*maze\.log //p" "/runs/logs/$base/5_2_route.log" | head -1 | sed "s/-drc_report_iter_step 5/-drc_report_iter_step 1/")"
case "$options" in *"-drc_report_iter_step 1") ;; *) echo "ERROR: options not found: $options" >&2; exit 1 ;; esac
make DESIGN_CONFIG="./designs/$PLATFORM/$DESIGN/config.mk" FLOW_VARIANT="$VARIANT" \
    DETAILED_ROUTE_ARGS="$options" do-5_2_route > /out/route.log 2>&1
python3 - "/runs/logs/$base/5_2_route.json" "$WORK_HOME/logs/$base/5_2_route.json" <<"PY"
import json, sys
old, new = (json.load(open(p)) for p in sys.argv[1:])
keep = lambda d: {k: v for k, v in d.items() if "drc_errors" in k or "wirelength" in k or k.endswith("vias")}
if keep(old) != keep(new):
    sys.exit(f"ERROR: the second routing differs from the run: {keep(old)} {keep(new)}")
PY
cp "$WORK_HOME/reports/$base"/5_route_drc*.rpt /out/
'
for variant in "$@"; do
    out="${runs_dir}/drc_passes/${design}/${variant}"
    if [ ! -f "${runs_dir}/results/${platform}/${design}/${variant}/5_2_route.odb" ]; then
        echo "${variant}: not routed, skipped"
        continue
    fi
    mkdir -p "$out"
    docker run --rm --name "orfs_drc_passes_${variant}" --network none --memory 6g \
        --platform linux/amd64 --user "$(id -u):$(id -g)" -e HOME=/tmp \
        -e PLATFORM="$platform" -e DESIGN="$design" -e VARIANT="$variant" \
        -v "${runs_dir}:/runs:ro" -v "${out}:/out" \
        "openroad/orfs@${digest}" bash -c "$container_script"
    echo "${variant}: $(ls "$out" | grep -c '\.rpt$') reports, same routing as the run"
done
