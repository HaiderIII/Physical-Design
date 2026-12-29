#!/usr/bin/env bash
# Run one built-in ORFS sky130hd design from RTL to GDS, then its KLayout DRC.
#
# Usage: scripts/run_orfs.sh <design> [clock_period_ns]
#        scripts/run_orfs.sh gcd         design as published, variant "base"
#        scripts/run_orfs.sh gcd 2.5     same with a 2.5 ns clock, variant "clk2p5"
#
# Works on x86-64 Linux (native) and Apple Silicon (Rosetta). Outputs stay in runs/{logs,objects,reports,results}/sky130hd/<design>/<variant>.
# The fixed container name allows only one run at a time.
set -euo pipefail

image_tag="26Q4-847-g6db8d4d4e"
image_digest="sha256:5bfb25c1947395a0dacfe85c369f2c044258e2238dde584c264cb591ee89c8e1"
image="openroad/orfs@${image_digest}"
platform="sky130hd"
container_name="orfs_sky130"
memory_limit="12g"
min_free_gib=12

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
    echo "Usage: $0 <design> [clock_period_ns]" >&2
    exit 2
fi
design="$1"
clock_period="${2:-}"
variant="base"
if [ -n "$clock_period" ]; then
    if ! [[ "$clock_period" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
        echo "ERROR: clock period must be a number in ns, got '${clock_period}'." >&2
        exit 2
    fi
    variant="clk${clock_period/./p}"
fi

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
runs_dir="${project_dir}/runs"
low_disk_flag="${runs_dir}/.low_disk"
mkdir -p "$runs_dir"
rm -f "$low_disk_flag"

free_gib() {
    df -Pk "$runs_dir" | awk 'NR == 2 { print int($4 / 1048576) }'
}

if ! docker info > /dev/null 2>&1; then
    echo "ERROR: Docker is not running." >&2
    exit 1
fi
if [ "$(free_gib)" -lt "$min_free_gib" ]; then
    echo "ERROR: only $(free_gib) GiB free, ${min_free_gib} GiB required." >&2
    exit 1
fi

echo "design=${design} variant=${variant} platform=${platform} image=${image_tag} free_gib=$(free_gib)"

# Stop the run if the disk drops below the limit.
watch_disk() {
    while sleep 5; do
        if [ "$(free_gib)" -lt "$min_free_gib" ]; then
            touch "$low_disk_flag"
            docker stop "$container_name" > /dev/null 2>&1 || true
            return
        fi
    done
}
watch_disk &
watcher_pid=$!
trap 'kill "$watcher_pid" 2> /dev/null || true' EXIT

# Runs inside the container. memory.peak is the cgroup high-water mark of the
# whole container, page cache included.
container_script='
set -euo pipefail
. /OpenROAD-flow-scripts/env.sh > /dev/null
export WORK_HOME=/work
cd "$FLOW_HOME"
[ -f "$DESIGN_CONFIG" ] || { echo "ERROR: $DESIGN_CONFIG not found" >&2; exit 1; }
if [ "$HOST_ARCH" = arm64 ] && ! grep -qi rosetta /proc/self/maps; then
    echo "ERROR: x86 emulation does not use Rosetta" >&2
    exit 1
fi
make_args=(DESIGN_CONFIG="$DESIGN_CONFIG" FLOW_VARIANT="$FLOW_VARIANT")
if [ -n "$CLOCK_PERIOD" ]; then
    # Copy of the published SDC in which only the clock period changes.
    sdc_in="$(dirname "$DESIGN_CONFIG")/constraint.sdc"
    sdc_out="/work/sdc/${DESIGN}_${FLOW_VARIANT}.sdc"
    if [ "$(grep -cE "^set clk_period [0-9.]+$" "$sdc_in")" -ne 1 ]; then
        echo "ERROR: no single \"set clk_period\" line in $sdc_in" >&2
        exit 1
    fi
    mkdir -p /work/sdc
    sed -E "s/^set clk_period [0-9.]+$/set clk_period ${CLOCK_PERIOD}/" "$sdc_in" > "$sdc_out"
    echo "== SDC change"
    diff "$sdc_in" "$sdc_out" || true
    make_args+=(SDC_FILE="$sdc_out")
fi
start=$(date +%s)
make "${make_args[@]}"
flow_end=$(date +%s)
make "${make_args[@]}" drc
drc_end=$(date +%s)
echo "== run summary"
echo "flow_seconds=$((flow_end - start))"
echo "drc_seconds=$((drc_end - flow_end))"
echo "container_peak_bytes=$(cat /sys/fs/cgroup/memory.peak)"
'

run_log="${runs_dir}/${design}_run.log"
[ "$variant" = base ] || run_log="${runs_dir}/${design}_${variant}_run.log"
status=0
docker run --rm --name "$container_name" \
    --platform linux/amd64 \
    --memory "$memory_limit" --memory-swap "$memory_limit" \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e HOST_ARCH="$(uname -m)" \
    -e DESIGN="$design" -e FLOW_VARIANT="$variant" -e CLOCK_PERIOD="$clock_period" \
    -e DESIGN_CONFIG="./designs/${platform}/${design}/config.mk" \
    -v "${runs_dir}:/work" \
    "$image" bash -c "$container_script" > "$run_log" 2>&1 || status=$?

if [ -e "$low_disk_flag" ]; then
    echo "ERROR: run stopped, less than ${min_free_gib} GiB free." >&2
    exit 1
fi
if [ "$status" -ne 0 ]; then
    echo "ERROR: run failed with exit code ${status}. Last lines of ${run_log}:" >&2
    tail -30 "$run_log" >&2
    exit "$status"
fi

sed -n '/^== run summary/,$p' "$run_log"
echo "free_gib=$(free_gib)"
ls -l "${runs_dir}/results/${platform}/${design}/${variant}/6_final.gds"
