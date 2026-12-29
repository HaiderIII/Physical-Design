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
- `gcd` with a 2.5 ns clock closes timing, variant `clk2p5`. See "Clock comparison".
- Illustrated PDF of the notebook: `docs/cahier-pdf/cahier.pdf`, state of 2026-12-29.
  `docs/cahier.md` stays the reference. Rebuild and check: see `docs/setup.md`.
  Figures are drawn from the run reports and the PDK, not typed by hand.
  Colour rule: readability first (text contrast 7 or more). The style starts from the
  base colours published by SBB CFF FFS, without logo. The project has no link with SBB.
- `scripts/check_cahier.py` checks the PDF: formulas, PDK data, every number, contrast.
  It cannot check sentences without numbers; it lists what a human must read.
- Page to follow the flow and compare runs: `scripts/flow_page.py`, see `docs/setup.md`.
- Track A, step 3: real metrics saved in
  `tests/fixtures/gcd_sky130hd_metadata.json`. The KLayout DRC count is not in it:
  read `reports/<platform>/<design>/<variant>/6_drc_count.rpt`.
- Public site with the papers and the flow metrics, in the separate repo `puces-ia`. After a
  new run, `python3 scripts/collecter.py` in that repo reads `runs/`, then commit and push.

## In progress (who, what, branch)
- Track B, harness in `agent/` without any LLM call: Claude, branch `main`, since 2026-12-29.

## Next
See `docs/plan.md`. Tracks A and B can run in parallel, one model on each.
- Track A is complete for `gcd`. Next design: `riscv32i`, not run yet.
- Track B: build the harness in `agent/`, without any LLM call.

## Reference clock (decided 2026-12-29)
`docs/plan.md` marks any negative setup slack as `infeasible`. The `gcd` baseline
has -1.24 ns at its default 1.1 ns clock, so it would be rejected. The owner
chose a slower clock for the baseline and kept the rule.

The reference is now 2.5 ns, variant `clk2p5`. It passes the rule (0 DRC, setup
+0.034 ns, hold +0.560 ns), but with a very small setup margin.

## Clock comparison (2026-12-29, gcd, one run each)
`scripts/run_orfs.sh gcd 2.5` copies the published SDC and changes only the clock
period. Input and output delays are 20 % of the period, so they change with it.

| Metric | 1.1 ns (`base`) | 2.5 ns (`clk2p5`) |
|--------|-----------------|-------------------|
| Setup slack / TNS | -1.245 / -51.44 ns | +0.034 / 0 ns |
| Setup violations | 61 | 0 |
| Hold slack | +0.431 ns | +0.560 ns |
| fmax | 426 MHz | 405 MHz |
| Cell area after synthesis | 2313 um2 | 2313 um2 |
| Final cell area, without fill | 4254 um2 | 3597 um2 |
| Utilization (same core) | 72.3 % | 61.1 % |
| Timing repair buffers | 164 (1149 um2) | 104 (639 um2) |
| Total power | 4.59 mW | 1.82 mW |
| Router DRC / KLayout DRC | 0 / 0 | 0 / 0 |
| Flow time | 55 s | 51 s |

Core area is 5886 um2 in both: it is set by `CORE_UTILIZATION`, not by the clock.

## Repeatability (2026-12-29, 2 runs of gcd, same laptop and image)
- Identical bytes: netlists, SDC, DEF and every ODB, from synthesis to finish.
- GDS: same geometry (KLayout `LayoutDiff`). Only the date records differ.
- SPEF: only the date line differs. JSON metrics: only `*__runtime` keys differ.
- DRC: 0 in both. Time: 55 s then 58 s of flow, 5 s then 6 s of DRC.
- Do not compare GDS or SPEF files by hash: the dates change it. Hash the DEF.
- Third `base` run after the clock option was added to the script: same DEF.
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
