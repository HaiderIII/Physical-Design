#!/usr/bin/env bash
# Final checks of a design built by scripts/run_blocks.sh, on the whole chip or on one block.
#
# Usage: scripts/check_blocks.sh <platform>/<design>[/<block>] drc|drc-flat|lvs|pins
#        ORFS_NAME=noc2x2_b scripts/check_blocks.sh sky130hd/noc2x2 lvs
#
# drc      : KLayout drawing rules, the platform's deck as it is (it works cell by cell, "deep")
# drc-flat : the same deck, same rules, on the flattened drawing: only the way to compute changes
# lvs      : KLayout compares the drawing with the circuit. The SKY130 deck joins the ground (VSS) and the
#            substrate (VNB) in the top cell only. For a design with blocks, the same line is applied to its
#            blocks too: the tap cells of a block tie them there as well (2805 in one router of noc2x2).
# pins     : on a block, every pin is real metal in the drawing (scripts/check_pins.py), a few seconds
# Exit code 1 if the check cannot run, or if it finds an error.
# No time limit: on a whole chip one check can last much longer than on a block.
set -euo pipefail

if [ $# -ne 2 ] || ! [[ "$1" =~ ^[a-z0-9]+/[a-z0-9_/-]+$ && "$2" =~ ^(drc|drc-flat|lvs|pins)$ ]]; then
    echo "Usage: $0 <platform>/<design>[/<block>] drc|drc-flat|lvs|pins" >&2
    exit 2
fi
design="$1"
check="$2"
project_dir="$(cd "$(dirname "$0")/.." && pwd)"
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' "${project_dir}/scripts/run_orfs.sh")"
top="$(cut -d/ -f2 <<< "$design")"
name="${ORFS_NAME:-$top}"
out="${project_dir}/runs/blocks/${name}"
part="$(basename "$design")"
log="${out}/${part}_${check}.log"
[ -d "$out" ] || { echo "ERROR: no result in ${out}" >&2; exit 3; }

mounts=(-v "${out}:/work")
config="./designs/${design}/config.mk"
if [ -d "${project_dir}/designs/${design}" ]; then
    mounts+=(-v "${project_dir}/designs:/designs:ro")
    config="/designs/${design}/config.mk"
fi

blocks="$(find "${project_dir}/designs/${design}" -mindepth 2 -maxdepth 2 -name config.mk -printf '%h\n' 2>/dev/null | xargs -rn1 basename)"

# shellcheck disable=SC2016
docker run --rm --init --name "orfs_check_${name}_${part}_${check}" --network none --platform linux/amd64 \
    --cpus 4 --memory 4g --memory-swap 4g \
    --user "$(id -u):$(id -g)" -e HOME=/tmp -e CONFIG="$config" -e CHECK="$check" -e PLATFORM_NAME="${design%%/*}" \
    -v "${project_dir}/scripts/check_pins.py:/check_pins.py:ro" -e NICKNAME="${design#*/}" -e BLOCK_NAMES="$blocks" \
    "${mounts[@]}" "openroad/orfs@${digest}" bash -c '
        set -euo pipefail
        . /OpenROAD-flow-scripts/env.sh > /dev/null
        export WORK_HOME=/work
        cd "$FLOW_HOME"
        if [ "$CHECK" = pins ]; then
            folder="/work/results/$PLATFORM_NAME/${NICKNAME//\//_}/base"
            exec /opt/orfs-python/bin/python3 /check_pins.py "$folder/$(basename "$NICKNAME").lef" "$folder/6_final.gds"
        fi
        options=()
        if [ "$CHECK" = drc-flat ]; then
            deck="platforms/$PLATFORM_NAME/drc/${PLATFORM_NAME}_drc.py"
            [ "$(grep -c "^MODE = \"deep\"$" "$deck")" = 1 ] || { echo "ERROR: deck not as expected"; exit 1; }
            sed "s/^MODE = \"deep\"$/MODE = \"flat\"/" "$deck" > /tmp/deck_flat.py
            diff "$deck" /tmp/deck_flat.py || true
            options=(KLAYOUT_DRC_FILE=/tmp/deck_flat.py)
        fi
        if [ "$CHECK" = lvs ] && [ -n "$BLOCK_NAMES" ]; then
            deck="platforms/$PLATFORM_NAME/lvs/${PLATFORM_NAME}_lvs.py"
            line="if c.name != deck.top_cell:"
            [ "$(grep -cF "$line" "$deck")" = 1 ] || { echo "ERROR: deck not as expected"; exit 1; }
            sed "s/$line/if c.name not in [deck.top_cell, $(printf "\"%s\", " $BLOCK_NAMES)]:/" "$deck" > /tmp/deck_blocks.py
            diff "$deck" /tmp/deck_blocks.py || true
            options=(KLAYOUT_LVS_FILE=/tmp/deck_blocks.py)
        fi
        start=$(date +%s)
        make DESIGN_CONFIG="$CONFIG" "${options[@]}" "${CHECK%-flat}"
        echo "== seconds=$(($(date +%s) - start)) peak_bytes=$(cat /sys/fs/cgroup/memory.peak)"
    ' > "$log" 2>&1 || { echo "ERROR: the check failed. Last lines of ${log}:" >&2; tail -20 "$log" >&2; exit 1; }
grep -E "Total violations|INFO : |ERROR : |^signal pins|^== " "$log"
! grep -qE "Total violations: [1-9]|^ERROR : " "$log"
