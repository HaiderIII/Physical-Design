#!/usr/bin/env bash
# Shortest clock that finished chips really meet. Prints design,variant,asked_ns,slack_ns,limit_ns.
# Usage: scripts/real_limit.sh ibex t0154 [t0163 ...]     (about 40 s per chip, JOBS=2 at the same time)
set -euo pipefail
cd "$(dirname "$0")/.."
digest="$(grep -oE 'sha256:[0-9a-f]{64}' scripts/run_orfs.sh | head -1)"
export design="$1" digest
shift
one() {
    docker run --rm --name "orfs_limit_${design}_$1" --network none --memory 2g --cpus 1 --platform linux/amd64 \
        --user "$(id -u):$(id -g)" -e HOME=/tmp -e DESIGN="$design" -e VARIANT="$1" \
        -v "$PWD/runs:/runs:ro" -v "$PWD/scripts:/scripts:ro" "openroad/orfs@${digest}" \
        timeout 300 /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad -exit -no_splash /scripts/real_limit.tcl 2>&1 |
        grep -E '^(LIMIT|ERROR)|rror' | sed 's/^LIMIT //'
}
export -f one
printf '%s\n' "$@" | xargs -P "${JOBS:-2}" -I{} bash -c 'one {}'
