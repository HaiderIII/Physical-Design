#!/usr/bin/env bash
# Run one hierarchical ORFS design: every block is hardened first, then placed in the top.
#
# Usage: scripts/run_blocks.sh <platform>/<design> [make target ...]
#        scripts/run_blocks.sh gf180/uart-blocks              design published by ORFS, to GDS
#        scripts/run_blocks.sh sky130hd/noc2x2 floorplan      design of this repository (designs/), one stage
#        scripts/run_blocks.sh sky130hd/noc2x2/dynamic_node_top_wrap SLEW_MARGIN=50   one block, one setting
#
# Separate from scripts/run_orfs.sh and from the trials of agent/: own container name, own
# folder (runs/blocks/<design>/), fewer cores and less memory, so both can run together.
# Run the same command again to continue where it stopped. ORFS_NAME=noc2x2_b puts the results in
# runs/blocks/noc2x2_b, to keep the ones of another try.
set -euo pipefail

if [ $# -lt 1 ] || ! [[ "$1" =~ ^[a-z0-9]+/[a-z0-9_/-]+$ ]]; then
    echo "Usage: $0 <platform>/<design> [make target ...]" >&2
    exit 2
fi
design="$1"
shift
project_dir="$(cd "$(dirname "$0")/.." && pwd)"
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' "${project_dir}/scripts/run_orfs.sh")"
name="${ORFS_NAME:-${design##*/}}"
out="${project_dir}/runs/blocks/${name}"
free_gib="$(df -Pk "$project_dir" | awk 'NR == 2 { print int($4 / 1048576) }')"
if [ "$free_gib" -lt 15 ]; then
    echo "ERROR: only ${free_gib} GiB free, 15 GiB required." >&2
    exit 3
fi
mkdir -p "$out"

# Designs of this repository are looked up first: give them names that ORFS does not use.
mounts=(-v "${out}:/work")
config="./designs/${design}/config.mk"
if [ -d "${project_dir}/designs/${design}" ]; then
    mounts+=(-v "${project_dir}/designs:/designs:ro")
    config="/designs/${design}/config.mk"
fi

# shellcheck disable=SC2016
docker run --rm --name "orfs_blocks_${name}" --network none --platform linux/amd64 \
    --cpus "${ORFS_CPUS:-6}" --memory 4g --memory-swap 4g \
    --user "$(id -u):$(id -g)" -e HOME=/tmp -e CONFIG="$config" -e NUM_CORES="${ORFS_CPUS:-6}" \
    "${mounts[@]}" "openroad/orfs@${digest}" bash -c '
        set -euo pipefail
        . /OpenROAD-flow-scripts/env.sh > /dev/null
        export WORK_HOME=/work
        cd "$FLOW_HOME"
        # SKY130: the KLayout table of the platform draws a pin only on the marker layer (datatype 16),
        # not on the metal (20). The wires of a top then stop 0.46 um before the wires of its blocks.
        # Same table, with each pin on both layers. scripts/check_blocks.sh ... pins checks the result.
        case "$CONFIG" in *sky130hd/*)
            table=/work/sky130hd_pins.lyt
            sed "s#\(.met5\.pin : 72/16.\)#\1$(for l in 1 2 3 4 5; do printf ";\x27+met%d.pin : %d/20\x27" "$l" $((67 + l)); done)#g" \
                platforms/sky130hd/sky130hd.lyt > /tmp/table.lyt
            [ "$(grep -c "+met3.pin : 70/20" /tmp/table.lyt)" -ge 1 ] || { echo "ERROR: KLayout table not as expected"; exit 1; }
            cmp -s /tmp/table.lyt "$table" || cp /tmp/table.lyt "$table"
            set -- KLAYOUT_TECH_FILE="$table" "$@"
        esac
        start=$(date +%s)
        make DESIGN_CONFIG="$CONFIG" "$@"
        echo "== seconds=$(($(date +%s) - start)) peak_bytes=$(cat /sys/fs/cgroup/memory.peak)"
    ' run "$@" > "${out}/run.log" 2>&1 || {
        echo "ERROR: the run failed. Last lines of ${out}/run.log:" >&2
        tail -30 "${out}/run.log" >&2
        exit 1
    }
tail -1 "${out}/run.log"
