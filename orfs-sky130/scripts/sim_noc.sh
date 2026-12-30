#!/usr/bin/env bash
# Simulate the 2x2 network: Yosys (in the ORFS image) turns the Verilog into C++, g++ compiles it.
# Usage: scripts/sim_noc.sh          the test must pass, and must refuse two networks wired wrong on purpose
set -euo pipefail
cd "$(dirname "$0")/.."
digest="$(sed -n 's/^image_digest="\(.*\)"/\1/p' scripts/run_orfs.sh)"
out="runs/blocks/sim_noc2x2"
for kind in good crossed_wire lost_credit; do
    mkdir -p "$out/$kind"
    cp designs/src/noc2x2/noc2x2.v "$out/$kind/noc2x2.v"
done
# One data wire taken from the wrong router; one "slot is free" wire cut.
sed -i 's/\.dataIn_N(s_data\[63:0\])/.dataIn_N({s_data[63:1], s_data[64]})/' "$out/crossed_wire/noc2x2.v"
sed -i 's/\.yummyIn_E(w_yummy\[3\])/.yummyIn_E(1'"'"'b0)/' "$out/lost_credit/noc2x2.v"
build_and_run() {
    ! [ "$1" = good ] && cmp -s designs/src/noc2x2/noc2x2.v "$out/$1/noc2x2.v" && { echo "ERROR: $1 was not changed" >&2; return 9; }
    docker run --rm --network none --memory 2g --user "$(id -u):$(id -g)" -v "$PWD/$out/$1:/out" "openroad/orfs@${digest}" bash -c '
        . /OpenROAD-flow-scripts/env.sh > /dev/null
        rtl=/OpenROAD-flow-scripts/flow/designs/src/dynamic_node/dynamic_node.pickle.v
        yosys -q -p "read_verilog $rtl /out/noc2x2.v; hierarchy -check -top noc2x2; proc; opt_clean; write_cxxrtl -noflatten -O3 -g0 /out/noc.cc"
        cp -r "$(dirname "$(command -v yosys)")/../share/yosys/include/backends/cxxrtl/runtime/cxxrtl" /out/' > "$out/$1/yosys.log" 2>&1 || { tail -5 "$out/$1/yosys.log" >&2; return 9; }
    # -noflatten: each module is compiled once. As one flat function, g++ needs minutes.
    timeout 80 g++ -std=c++17 -O2 -w -I "$out/$1" -o "$out/$1/tb" tests/noc2x2_tb.cpp || return 9
    timeout 60 "$out/$1/tb" > "$out/$1/result.txt"
}
declare -A job
for kind in good crossed_wire lost_credit; do build_and_run "$kind" & job[$kind]=$!; done
declare -A code
for kind in good crossed_wire lost_credit; do code[$kind]=0; wait "${job[$kind]}" || code[$kind]=$?; done
cat "$out/good/result.txt"
echo "crossed_wire: $(tail -1 "$out/crossed_wire/result.txt")"
echo "lost_credit: $(tail -1 "$out/lost_credit/result.txt")"
if [ "${code[good]}" -ne 0 ] || [ "${code[crossed_wire]}" -ne 1 ] || [ "${code[lost_credit]}" -ne 1 ]; then
    echo "ERROR: expected codes 0 1 1, got ${code[good]} ${code[crossed_wire]} ${code[lost_credit]}" >&2
    exit 1
fi
echo "OK: the network passes, the two faulty ones are refused"
