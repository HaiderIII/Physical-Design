# Current state

Update this file in the same commit as the work it describes.

Last update: 2026-12-29

## Done
- ORFS image chosen and pinned, run script written and adapted for Linux.
- Agent brief and its review written in `docs/agent-brief.md`.
- Plan revised after a third review: `docs/plan.md`.
- Track A, step 1: `scripts/run_orfs.sh gcd` completed on the IdeaPad (exit code 0,
  0 router DRC, 0 KLayout DRC, setup timing violated). Details to follow.
- Track A, step 3: real metrics saved in
  `tests/fixtures/gcd_sky130hd_metadata.json`. The KLayout DRC count is not in it:
  read `reports/<platform>/<design>/<variant>/6_drc_count.rpt`.

## In progress (who, what, branch)
- Claude Opus 5.6, track A on the IdeaPad: machine check, then first `gcd` run
  (`main`). Track B is free.

## Next
See `docs/plan.md`. Tracks A and B can run in parallel, one model on each.
- Track A: on the IdeaPad, run `scripts/run_orfs.sh gcd` and fix what breaks.
  Record wall time, peak memory and metrics here. Then run it a second time.
- Track B: build the harness in `agent/`, without any LLM call.
