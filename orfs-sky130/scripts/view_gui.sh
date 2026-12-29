#!/usr/bin/env bash
# Open a finished ORFS sky130hd design in the OpenROAD GUI (Linux desktop only).
#
# Usage: scripts/view_gui.sh [design] [stage]
#        e.g. scripts/view_gui.sh gcd final     stages: floorplan place cts route final
#
# The GUI comes from the ORFS image, nothing is installed on the host. runs/ is
# mounted read-only, so nothing done in the GUI can change the results.
set -euo pipefail

design="${1:-gcd}"
stage="${2:-final}"
platform="sky130hd"

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
runs_dir="${project_dir}/runs"
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' "${project_dir}/scripts/run_orfs.sh")"

if [ ! -d "${runs_dir}/results/${platform}/${design}/base" ]; then
    echo "ERROR: no result for ${design}. Run scripts/run_orfs.sh ${design} first." >&2
    exit 1
fi
if [ -z "${DISPLAY:-}" ]; then
    echo "ERROR: DISPLAY is not set, a graphical session is required." >&2
    exit 1
fi

xauth_args=()
if [ -n "${XAUTHORITY:-}" ]; then
    xauth_args=(-e XAUTHORITY=/tmp/xauth -v "${XAUTHORITY}:/tmp/xauth:ro")
fi

exec docker run --rm --name orfs_gui \
    --platform linux/amd64 --network none --memory 6g \
    --hostname "$(hostname)" --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e QT_X11_NO_MITSHM=1 -e DISPLAY \
    "${xauth_args[@]}" \
    -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
    -v "${runs_dir}:/work:ro" \
    "openroad/orfs@${digest}" bash -c '
        . /OpenROAD-flow-scripts/env.sh > /dev/null
        export WORK_HOME=/work
        cd "$FLOW_HOME"
        make DESIGN_CONFIG="./designs/$1/$2/config.mk" "gui_$3"
    ' _ "$platform" "$design" "$stage"
