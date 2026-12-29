# Current state

Update this file in the same commit as the work it describes.

Last update: 2026-12-29

## Done
- ORFS image chosen and pinned, run script written and adapted for Linux.
- Agent brief and its review written in `docs/agent-brief.md`.

## In progress (who, what, branch)
- Nothing.

## Next
1. On the IdeaPad: run `scripts/run_orfs.sh gcd` and fix what breaks.
2. Record the wall time, peak memory and `metadata.json` of `gcd` here.
3. Run the same configuration twice to check that results are repeatable.
4. Run `riscv32i`.
5. Only then write the agent loop.

## Open decisions
- Where the agent lives: here, or in the existing `eda-copilot-openroad` repo.
