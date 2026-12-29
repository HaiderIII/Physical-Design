# Current state

Update this file in the same commit as the work it describes.

Last update: 2026-12-29

## Done
- ORFS image chosen and pinned, run script written and adapted for Linux.
- Agent brief and its review written in `docs/agent-brief.md`.
- Plan revised after a third review: `docs/plan.md`.
- Track A, step 1: `scripts/run_orfs.sh gcd` completed on the IdeaPad (exit code 0,
  0 router DRC, 0 KLayout DRC, setup timing violated). Measurements below.
- Track A, step 2: second `gcd` run, same settings, same result. See "Repeatability".
- Track A, step 3: real metrics saved in
  `tests/fixtures/gcd_sky130hd_metadata.json`. The KLayout DRC count is not in it:
  read `reports/<platform>/<design>/<variant>/6_drc_count.rpt`.

## In progress (who, what, branch)
- Claude Opus 5.6, track A on the IdeaPad: `gcd` with a 2.5 ns clock, and viewer
  options `--gates` and `--web` (`main`). Track B is free.

## Next
See `docs/plan.md`. Tracks A and B can run in parallel, one model on each.
- Track A is complete for `gcd`. Next design: `riscv32i`, not run yet.
- Track B: build the harness in `agent/`, without any LLM call.

## Open question for the owner
`docs/plan.md` marks any negative setup slack as `infeasible`. The `gcd` baseline
has -1.24 ns at its default 1.1 ns clock, so it would be rejected. Either choose a
slower clock for the baseline, or change the rule. Nothing was changed.

## Repeatability (2026-12-29, 2 runs of gcd, same laptop and image)
- Identical bytes: netlists, SDC, DEF and every ODB, from synthesis to finish.
- GDS: same geometry (KLayout `LayoutDiff`). Only the date records differ.
- SPEF: only the date line differs. JSON metrics: only `*__runtime` keys differ.
- DRC: 0 in both. Time: 55 s then 58 s of flow, 5 s then 6 s of DRC.
- Do not compare GDS or SPEF files by hash: the dates change it. Hash the DEF.
- Not tested: another machine, another thread count, a larger design.

A rerun in the same folder does nothing, because `make` finds everything up to date.
For the repeat, the script was copied to `runs/repeat2/scripts/` and run from there.

## First gcd run (2026-12-29, IdeaPad, variant `base`)

| Metric | Value |
|--------|-------|
| Flow / DRC time | 55 s / 5 s |
| Container peak memory | 478 MiB (page cache included) |
| Clock period | 1.1 ns (909 MHz) |
| Setup slack / TNS | -1.245 ns / -51.44 ns, 61 violations |
| Hold slack | +0.431 ns, 0 violations |
| Minimum period / fmax | 2.34 ns / 426 MHz |
| Die / core area | 6404 / 5886 um2 |
| Cell area, without fill | 4254 um2, 513 cells, 72.3 % utilization |
| Total power | 4.59 mW (default activity, not a simulation) |
| Router DRC / KLayout DRC | 0 / 0 |
| LVS | not run |

Setup slack and cell area by stage:

| Stage | Setup slack (ns) | Cell area (um2) |
|-------|------------------|-----------------|
| Synthesis | not reported | 2313 |
| Floorplan | -1.107 | 2811 |
| Global placement | -1.201 | 3834 |
| CTS | -1.233 | 4179 |
| Global routing | -1.256 | 4254 |
| Finish | -1.245 | 4254 |

Commands:

```bash
scripts/run_orfs.sh gcd
B=sky130hd/gcd/base
cat runs/reports/$B/6_drc_count.rpt      # KLayout DRC count
cat runs/logs/$B/6_report.json           # final metrics
less runs/reports/$B/6_finish.rpt        # timing paths and power

# metadata.json, from the results already in runs/
digest=$(sed -n 's/^image_digest="\(.*\)"/\1/p' scripts/run_orfs.sh)
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$PWD/runs:/work" "openroad/orfs@$digest" bash -c '
    . /OpenROAD-flow-scripts/env.sh > /dev/null
    export WORK_HOME=/work; cd "$FLOW_HOME"
    make DESIGN_CONFIG=./designs/sky130hd/gcd/config.mk metadata-generate'
```
