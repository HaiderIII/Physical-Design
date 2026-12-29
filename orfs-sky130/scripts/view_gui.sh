#!/usr/bin/env bash
# Open a finished ORFS sky130hd design in the OpenROAD viewer (Linux desktop only).
#
# Usage: scripts/view_gui.sh [--gates | --web] [design] [stage] [variant]
#   scripts/view_gui.sh gcd                      final chip, default view
#   scripts/view_gui.sh --gates gcd              cells, pins and names, no fill or power
#   scripts/view_gui.sh --web gcd                viewer in the browser, Ctrl+C to stop
#   scripts/view_gui.sh --gates gcd final clk2p5 same view for another variant
# Stages: floorplan place cts route final
#
# The viewer comes from the ORFS image, nothing is installed on the host. runs/ is
# mounted read-only, so nothing done in the viewer can change the results.
set -euo pipefail

mode="qt"
case "${1:-}" in
    --gates) mode="gates"; shift ;;
    --web) mode="web"; shift ;;
    -*) echo "Usage: $0 [--gates | --web] [design] [stage] [variant]" >&2; exit 2 ;;
esac
design="${1:-gcd}"
stage="${2:-final}"
variant="${3:-base}"
platform="sky130hd"

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
runs_dir="${project_dir}/runs"
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' "${project_dir}/scripts/run_orfs.sh")"

if [ ! -d "${runs_dir}/results/${platform}/${design}/${variant}" ]; then
    echo "ERROR: no result for ${design}, variant ${variant}. Run scripts/run_orfs.sh first." >&2
    exit 1
fi

target="gui_${stage}"
extra_make=""
if [ "$mode" = web ]; then
    # Host network because the server listens on 127.0.0.1 only. Its address holds an
    # access token: do not share it, the viewer gives access to a Tcl shell.
    target="web_${stage}"
    view_args=(--network host)
    echo "Open the \"Viewer url\" printed below. Press Ctrl+C here to stop."
else
    if [ -z "${DISPLAY:-}" ]; then
        echo "ERROR: DISPLAY is not set, a graphical session is required." >&2
        exit 1
    fi
    view_args=(--network none --hostname "$(hostname)" -e DISPLAY -e QT_X11_NO_MITSHM=1
        -v /tmp/.X11-unix:/tmp/.X11-unix:ro)
    if [ -n "${XAUTHORITY:-}" ]; then
        view_args+=(-e XAUTHORITY=/tmp/xauth -v "${XAUTHORITY}:/tmp/xauth:ro")
    fi
    if [ "$mode" = gates ]; then
        view_args+=(-v "${project_dir}/scripts/gates_view.tcl:/gates_view.tcl:ro")
        extra_make="PLATFORM_TCL=/gates_view.tcl"
    fi
fi

# The web viewer ignores Ctrl+C, so the script stops the container itself.
name="orfs_view_${mode}"
trap 'docker stop -t 3 "$name" > /dev/null 2>&1 || true' INT TERM
docker run --rm --init --name "$name" \
    --platform linux/amd64 --memory 6g \
    --user "$(id -u):$(id -g)" -e HOME=/tmp \
    "${view_args[@]}" \
    -v "${runs_dir}:/work:ro" \
    "openroad/orfs@${digest}" bash -c '
        . /OpenROAD-flow-scripts/env.sh > /dev/null
        export WORK_HOME=/work
        cd "$FLOW_HOME"
        exec make DESIGN_CONFIG="./designs/$1/$2/config.mk" FLOW_VARIANT="$3" "$4" ${5:+"$5"}
    ' _ "$platform" "$design" "$variant" "$target" "$extra_make" &
status=0
wait $! || status=$?
exit "$status"
