# Current state

Update this file in the same commit as the work it describes.

Last update: 2026-12-29

## Done
- ORFS image chosen and pinned, run script written and adapted for Linux.
- Agent brief and its review written in `docs/agent-brief.md`.
- Plan revised after a third review: `docs/plan.md`.

## In progress (who, what, branch)
- Nothing.

## Next
See `docs/plan.md`. Tracks A and B can run in parallel, one model on each.
- Track A: on the IdeaPad, run `scripts/run_orfs.sh gcd` and fix what breaks.
  Record wall time, peak memory and metrics here. Then run it a second time.
- Track B: build the harness in `agent/`, without any LLM call.
