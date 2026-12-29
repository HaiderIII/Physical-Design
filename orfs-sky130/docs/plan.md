# Plan

Decided on 2026-12-29 after reviews by three models (Mistral, Claude, ChatGPT).
Where it differs from `agent-brief.md`, this file wins.

## Goal
Build a reproducible environment that measures whether an LLM can diagnose and
improve a physical design result, using the EDA tools as the verifier. The agent
is one entrant. The environment, the checks and the comparison are the product.

## Two parallel tracks

**A. Flow** (needs the laptop)
1. Run `gcd` from RTL to GDS, with DRC.
2. Run it twice with the same settings: is the result identical?
3. Save a real `metadata.json` as a test fixture. This unblocks the end of track B.

**B. Harness** (no OpenROAD run needed, no LLM yet), in `agent/`
1. Pydantic models: parameters with bounds, run record, verdict.
2. Runner: one `FLOW_VARIANT` per trial, timeout, one run at a time.
3. Metrics reader for `metadata.json`. A missing metric is "unknown", never 0.
4. Append-only JSONL log of every trial.
5. Tests with a fake runner covering crash, timeout, missing metric, DRC errors.

Do not guess metric names in track B: wait for the fixture from track A.

## Verdict and score
1. `failed`: crash, timeout or missing metric. Kept in the log.
2. `infeasible`: DRC errors, or setup or hold slack below zero. Kept in the log.
3. `valid`: ranked by the objective.

Reference clock for `gcd`: 2.5 ns, decided by the owner on 2026-12-29. The published
1.1 ns gives -1.24 ns of setup slack, so its baseline would be `infeasible`. Run it
with `scripts/run_orfs.sh gcd 2.5` (variant `clk2p5`). The rule above is unchanged.

First objective: smallest core area, at a fixed clock. Report power and slack
beside it.

Objective since 2026-12-29, decided by the owner: shortest clock period among valid runs,
task `gcd-speed`. The entrant picks the clock inside the range published by ORFS (0.8 to
5.0 ns). The reason: random search came within 0.7 % of the smallest core the settings allow,
so the area goal could not separate two entrants. The score is the period that was asked for
and met, not "period minus slack": input and output delays are 20 % of the period.

The verdict must not depend on the LLM. For later training experiments, the same verdict and
score can serve as a reward.

## Guardrails
- The LLM can only call typed tools. No shell, no free Tcl.
- RTL, SDC, PDK and baseline are read-only. Their hashes are checked per run.
- Each record holds parameters, hashes, image digest, model, prompt version,
  metrics, run time and API cost.

## First parameters
`CORE_UTILIZATION`, `PLACE_DENSITY_LB_ADDON` and `CTS_CLUSTER_SIZE`, within the
`gcd` ranges published in ORFS. Use the density add-on rather than an absolute
`PLACE_DENSITY`, which can fall below what the placer needs.

## Comparison
Same design, clock, parameter space and number of runs for each entrant:
random search, AutoTuner, LLM. Keep them separate at first: an LLM and optimiser
hybrid would hide which one helped. Repeat the comparison and publish failures.

`gcd` only tests the plumbing. Draw conclusions from `riscv32i` and `ibex`.

## What the LLM should add
Numeric search is the optimiser's job. The LLM must read timing reports, state a
cause, predict the effect of its change, then be checked against the result.
Measure the share of correct predictions, not only the final area.

## Milestones
1. `gcd` runs and is repeatable.
2. Harness passes its tests, then drives a real `gcd` run.
3. Random search and AutoTuner references.
4. LLM entrant on `gcd`, then `riscv32i` and `ibex`.
5. Diagnosis benchmark: known problems injected into a design, automatic grading.
6. Optional: fine-tune a small open model with the verdict as reward.

## Code location
New code goes in `agent/`. `eda-copilot-openroad` generates Tcl scripts and has
no tests, while this project drives ORFS through `make`: use it for reference.
