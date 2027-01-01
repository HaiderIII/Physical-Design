# Current state

Update this file in the same commit as the work it describes.

Last update: 2027-01-01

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
- Whole notebook as a PDF: `scripts/cahier_notes.py` writes `docs/cahier-pdf/notes.pdf` from `docs/cahier.md` and checks that no
  line is missing. Run it again after new entries. Do not edit the PDF or `notes.tex`.
- `scripts/check_cahier.py` checks the PDF: formulas, PDK data, every number, contrast.
  It cannot check sentences without numbers; it lists what a human must read.
- Page to follow the flow and compare runs: `scripts/flow_page.py`, see `docs/setup.md`.
- Track A, step 3: real metrics saved in
  `tests/fixtures/gcd_sky130hd_metadata.json`. The KLayout DRC count is not in it:
  read `reports/<platform>/<design>/<variant>/6_drc_count.rpt`.
- Track B: test bench in `agent/`, no LLM. 18 tests with a fake flow, then real `gcd` runs.
  See "Test bench". Milestone 2 of `docs/plan.md` is reached.
- Public site with the papers and the flow metrics, in the separate repo `puces-ia`. After a
  new run, `python3 scripts/collecter.py` in that repo reads `runs/`, then commit and push.
  It leaves out the bench tests (entrants `baseline` and `check`). For the picture of the DRC
  errors, run `scripts/drc_passes.sh gcd <variant>` here first.

- Milestone 3, first half: random search on `gcd`, 20 trials. See "Random search".
- Milestone 3, random search with the speed goal (task `gcd-speed`), 20 trials. See "Random
  search, fastest chip".
- Milestone 3, bisection on the clock (`agent/bisection.py`), 12 trials. See "Bisection, fastest
  chip". The public site has a page on the test bench (`/tests`).
- Milestone 3 is reached: TPE, the default algorithm of AutoTuner (`agent/tpe_search.py`), 20
  trials. See "TPE search, fastest chip". The entrant to beat is bisection, 412 MHz.
- Milestone 4, `gcd`: LLM entrant (`agent/llm_search.py`), 20 trials. 410 MHz: better than random
  and TPE, not better than bisection. See "LLM entrant, fastest chip: the results".
- `scripts/substeps.py`: the sub-steps of a run (state, time, commands, measures), finished or
  still running. The public site uses it, also live (`scripts/direct.py` in the site repo).
- `scripts/drc_passes.sh`: where the DRC errors were after each routing pass, for a finished
  run. It routes a copy again and checks that the result is the same as in the run.
- Hierarchical designs (2026-12-30). `scripts/run_blocks.sh` builds the blocks, then the top; `scripts/check_blocks.sh` runs
  `drc`, `lvs` and `pins`. Results in `runs/blocks/`, containers `orfs_blocks_*` and `orfs_check_*`, separate from the trials.
  - `gf180/uart-blocks`: one hardened block in a top. Timing and routing clean, no KLayout deck for DRC or LVS here.
  - `sky130hd/noc2x2`: 2x2 network of a hardened `dynamic_node` router, 8 ns. Final result `runs/blocks/noc2x2_f`: router and
    top both DRC 0 and LVS match, no slew or cap violation. Top checks: about 10 min (DRC), 28 min (LVS).
  - Two traps on `sky130hd`: the platform's KLayout table draws block pins on datatype 16 only, so the top's wires touch
    nothing (fixed in `run_blocks.sh`); the LVS deck ties VSS and VNB in the top cell only (extended in `check_blocks.sh`).
  - The older tries `noc2x2*` in `runs/blocks/` are kept on purpose, the cahier refers to them.

- Milestone 4 is reached (2026-12-31): `ibex`, 12 trials for each of the four entrants. The LLM wins with 98 MHz. See "ibex: final
  table", and read "The clock really met" before you use this ranking: the score misses the fastest chips.
- Milestone 5, first version (2026-12-30): diagnosis benchmark in `diagnosis/`. One known fault per chip, the entrant names the cause
  from a list of ten and quotes the reports. Results in `runs/diagnosis/answers.jsonl`, `python3 -m diagnosis.quiz score <design>`.
  - `gcd`, 23 chips, thresholds written with these chips known: simple program 22, LLM 20 (one answer per chip).
  - `riscv32i`, 18 chips, thresholds frozen before (`7a9568f`): simple program 16, LLM 16 by majority of three (49 of 54 answers).
    No false alarm on sound chips, every quote is real. The LLM does not beat ten thresholds here; their mistakes differ.
  - Not done: running the repair that the LLM proposes; two faults at once (`rv-*` at 8 ns are such chips); no list of causes.
  - Three exams on `riscv32i` were thrown away because the sound chips were not valid. Check them first: `diagnosis/sound.py`.

## In progress (who, what, branch)
- PyTorch lessons in `predictor/` (since 2026-12-30): a small model that guesses the slack of a chip from the trials already done.
  **The owner writes the model code.** Do not fill the holes marked « À TOI » in `predictor/lecon1.py`, and do not commit a solution
  in their place. Explain and correct only. Environment: `.venv-torch`, see `predictor/lecon1.md`.
  - Learning notebook: `docs/cahier-pdf/pytorch.pdf` (source `pytorch.tex`), printed by the owner and kept in a folder.
    The answer of a hole goes in only after the owner has found it. Lesson 1 is in it (2027-01-01), lesson 2 (small ReLU network) is next.
    After a change: `.venv-torch/bin/python scripts/check_pytorch.py`, then `latexmk -pdf pytorch.tex` in its folder.
  - `predictor/mes-notes.md` belongs to the owner: an AI adds questions there, never answers.

## Next
See `docs/plan.md`. Tracks A and B can run in parallel, one model on each.
- Contest, possible second version: score the clock a chip really meets, not the clock asked for. See "The clock really met".

## Test bench (2026-12-29)
```bash
uv venv .venv && uv pip install --python .venv/bin/python -r agent/requirements.txt
.venv/bin/python -m unittest tests.test_agent          # 9 s, no Docker needed
.venv/bin/python -m agent run --core-utilization 45    # one real trial, about 55 s
.venv/bin/python -m agent log                          # every trial and the best one
```

- `models.py`: the three settings with the ranges ORFS publishes for `gcd`. The clock is in
  the task, so an entrant cannot relax it.
- `metrics.py`: reads `metadata.json` and the KLayout DRC count, gives the verdict.
- `runner.py`: one trial at a time (file lock and container name), 600 s limit.
- `log.py`: `runs/trials.jsonl`, one line per trial, each with the hash of the line before.
  Editing or removing a line is detected, except for the very last lines.
- The run script mounts only the folders of the trial, without network. Hashes of RTL, config,
  PDK and SDC are taken before and after the flow and compared with `agent/tasks.py`.
- Outcome `environment` (Docker stopped, disk full, other run in progress) is logged as
  `failed` but must not count against an entrant.

Real trials, `gcd`, 2.5 ns clock, one run each:

| Trial | Settings | Verdict | Core area | Setup slack |
|-------|----------|---------|-----------|-------------|
| t0001 | published | failed: library cache not writable, script then fixed | unknown | unknown |
| t0002 | published | valid | 5886 um2 | +0.034 ns |
| t0003 | utilization 45, density add-on 0.1, cluster 30 | valid | 4848 um2 | +0.022 ns |
| t0004 | published, 10 s limit on purpose | failed: timeout | unknown | unknown |
| t0005 | published, Ctrl+C on purpose | failed: interrupted | unknown | unknown |

t0002 gives the same DEF and netlist, byte for byte, as `clk2p5`. t0003 shows that the three
settings reach OpenROAD (checked in its logs). It was picked by hand and run once: it is not
a baseline. No container was left after t0004 and t0005.

## Random search (2026-12-29, gcd, 2.5 ns, 20 trials, seed 1)
```bash
.venv/bin/python -m agent random --trials 20 --seed 1   # 18 min; run again to resume
```
Number of trials, seed, ranges and goal (smallest core area among valid trials) were fixed
before the first run. Every trial finished: 15 valid, 5 infeasible, all 5 because of setup
timing. DRC is 0 in all 20.

| Trial | Utilization | Density add-on | Cluster | Verdict | Core area | Setup slack |
|-------|-------------|----------------|---------|---------|-----------|-------------|
| t0021 (best) | 49 | 0.004 | 152 | valid | 4444 um2 | +0.013 ns |
| t0022 | 49 | 0.128 | 57 | valid | 4444 um2 | +0.007 ns |
| t0013 | 48 | 0.063 | 15 | valid | 4504 um2 | +0.005 ns |
| t0025 | 42 | 0.100 | 118 | valid | 5205 um2 | +0.017 ns |
| t0011 | 42 | 0.089 | 194 | infeasible | 5205 um2 | -0.036 ns |
| t0012 | 45 | 0.046 | 36 | infeasible | 4848 um2 | -0.014 ns |
| t0015 | 50 | 0.176 | 185 | infeasible | 4414 um2 | -0.006 ns |
| t0018 | 50 | 0.099 | 69 | infeasible | 4414 um2 | -0.064 ns |

The other trials are in `runs/trials.jsonl`. Best so far: 9284 um2 after 1 trial, 6350 after
3, 4504 after 8, 4444 after 16. Published settings: 5886 um2.

Limits:
- One seed only: another seed can give another best trial.
- Core area depends only on utilization, whose maximum is 50. An entrant can gain at most
  0.7 % over t0021 (4414 against 4444 um2). This goal cannot show that an LLM is better.
- Near the limit, timing does not follow utilization: 48 and 49 pass, 42, 44 and 45 failed once.
  Margins are a few ps. No trial was repeated here; earlier repeats gave identical results.

## Random search, fastest chip (2026-12-29, gcd-speed, 20 trials, seed 1)
```bash
.venv/bin/python -m agent --task gcd-speed random --trials 20 --seed 1
```
Fixed before the first run (commit `bcc96ac`): 20 trials, seed 1, clock between 0.8 and 5.0 ns
(range published by ORFS), same three settings, goal = shortest period among valid trials.
Every trial finished: 13 valid, 7 infeasible, all 7 because of setup timing. DRC is 0 in all 20.

| Trial | Clock | Utilization | Density add-on | Cluster | Verdict | Setup slack |
|-------|-------|-------------|----------------|---------|---------|-------------|
| t0043 (best) | 2.452 ns, 408 MHz | 48 | 0.100 | 139 | valid | +0.002 ns |
| t0045 | 2.342 ns, 427 MHz | 32 | 0.083 | 54 | infeasible | -0.065 ns |
| t0041 | 2.932 ns, 341 MHz | 36 | 0.187 | 118 | valid | +0.078 ns |
| t0033 | 3.074 ns, 325 MHz | 20 | 0.004 | 176 | valid | +0.150 ns |

Best so far: 283 MHz after 2 trials, 325 after 7, 341 after 15, 408 after 17.

Limits:
- The limit of `gcd` with these settings is not known. No trial tested a clock between 2.342
  and 2.452 ns.
- Random search wastes most trials far from the limit: 18 of the 20 clocks are more than 15 %
  away from 2.452 ns. A plain bisection on the clock would get close with fewer trials. The LLM
  must be compared with that too, not only with chance.
- One seed only, no trial repeated.
- Trial times are not comparable: the laptop dropped to 0.4 GHz several times (package power
  3 to 4 W, on mains, 68 C, battery not charging). Later the same day it went from 100 C to
  0.4 GHz within a minute, then stayed there at 69 C: ~~heat and power supply are both suspects.~~
  Correction, 2026-12-29: heat is the suspect. The battery stops at 59 % because the conservation mode
  of the laptop is on, so "not charging" is normal and says nothing against the charger. t0042 took 374 s of the 600 s allowed.
  Results do not depend on speed, but a trial could hit the time limit.

Control: t0026 ran the new task with the clock and settings of t0021. Same DEF and netlist.
Control: t0047 repeated the best trial, t0043. Same DEF and netlist.

## Bisection, fastest chip (2026-12-29, gcd-speed, 12 trials)
```bash
.venv/bin/python -m agent --task gcd-speed bisect --trials 20   # stopped by itself after 12, 21 min
```
Fixed before the first run (commit `f52e9f6`): at most 20 trials, clock from 0.8 to 5.0 ns, other
settings as published, stop at 1 ps. A valid trial moves the slow end, any other the fast end.
6 valid, 6 infeasible, all 6 because of setup timing. DRC is 0 in all 12.

| Trial | Clock | Verdict | Setup slack |
|-------|-------|---------|-------------|
| t0048 | 2.900 ns, 345 MHz | valid | +0.110 ns |
| t0049 | 1.850 ns, 541 MHz | infeasible | -0.518 ns |
| t0050 | 2.375 ns, 421 MHz | infeasible | -0.127 ns |
| t0051 | 2.637 ns, 379 MHz | valid | +0.023 ns |
| t0052 | 2.506 ns, 399 MHz | valid | +0.007 ns |
| t0053 | 2.440 ns, 410 MHz | valid | +0.015 ns |
| t0054 | 2.407 ns, 415 MHz | infeasible | -0.064 ns |
| t0055 | 2.423 ns, 413 MHz | infeasible | -0.022 ns |
| t0056 | 2.431 ns, 411 MHz | valid | +0.00006 ns |
| t0057 (best) | 2.427 ns, 412 MHz | valid | +0.021 ns |
| t0058 | 2.425 ns, 412 MHz | infeasible | -0.066 ns |
| t0059 | 2.426 ns, 412 MHz | infeasible | -0.040 ns |

It passed the best random trial (408 MHz, trial 17) at trial 6. This is the reference to beat.

Limits:
- Near the limit the slack is not monotonic: one ps less moves it from +0.021 to -0.040 ns. So
  2.427 ns is a limit found by this path, not the limit of `gcd`. A shorter period may pass.
- The gain over random search is 1 %, with the published settings only. Bisection for each
  setting was not tried.

Control: t0060 repeated t0057. Same DEF and netlist.

## TPE search, fastest chip (2026-12-29, gcd-speed, 20 trials, seed 1)
```bash
.venv/bin/python -m agent --task gcd-speed tpe --trials 20 --seed 1   # 22 min
```
This is the default algorithm of AutoTuner, not the AutoTuner program. Fixed before the first run
(commit `edf28f6`): hyperopt 0.3.0 and gamma 0.25 as in AutoTuner, same settings and ranges as
random search. Changed on purpose: 5 random trials at the start instead of 20 (20 would use the
whole budget), and valid trials ranked by clock, others after them by lateness.
12 valid, 8 infeasible, all 8 because of setup timing. DRC is 0 in all 20.

| Trial | Clock | Utilization | Density add-on | Cluster | Verdict | Setup slack |
|-------|-------|-------------|----------------|---------|---------|-------------|
| t0063 (best) | 2.498 ns, 400 MHz | 35 | 0.001 | 174 | valid | +0.005 ns |
| t0079 | 2.474 ns, 404 MHz | 36 | 0.067 | 29 | infeasible | -0.016 ns |
| t0067 | 2.337 ns, 428 MHz | 44 | 0.002 | 131 | infeasible | -0.133 ns |
| t0062 | 2.563 ns, 390 MHz | 28 | 0.084 | 22 | valid | +0.033 ns |

Best is trial 3, one of the 5 random ones: the 15 chosen trials did not improve it.

| Entrant | Best | Found at trial | Trials used |
|---------|------|----------------|-------------|
| Bisection | 2.427 ns, 412 MHz | 10 | 12 |
| Random, seed 1 | 2.452 ns, 408 MHz | 17 | 20 |
| TPE, seed 1 | 2.498 ns, 400 MHz | 3 | 20 |

Limits:
- One seed for random and one for TPE. This does not show that TPE is worse than chance.
- TPE searches four settings with 15 chosen trials. Bisection searches one, and it is told that
  slower is easier. AutoTuner is normally given many more trials.

Control: t0081 repeated t0063. Same DEF and netlist.

## LLM entrant, fastest chip: the rules (2026-12-29, before the first trial)
```bash
.venv/bin/python -m agent --task gcd-speed llm --trials 20
.venv/bin/python -m agent --task gcd-speed predictions --entrant llm-opus-5-6
```
- Model `claude-opus-5-6`, effort `medium` (its default), one run. It is asked through the Claude Code
  program with a Claude subscription. `agent/claude_cli.py` refuses an answer that used an API key or
  could be billed. `api_cost_usd` in the log is the list price of the same calls, not a bill.
- Same task, settings, ranges, judge and budget as the others: 20 trials, all used.
- It has no tool, no file, no memory. The question (`agent/llm_search.py`, prompt version 1) holds the
  SDC, all its own trials, and the setup part of the timing report of its latest trial and of its
  best valid one. It is not told that others played, nor their results.
- Before each trial it gives a cause, the instance names that support it, its change, the verdict and
  the setup slack it expects. These are in the log with the result.
- An answer outside the ranges, or settings already tried, is sent back with the reason, 3 calls
  at most for one trial, then the run stops. An accepted answer is saved, so that a restart cannot
  ask for a second choice.
- Chips: same score as the others. The entrant to beat is bisection, 2.427 ns.
- Predictions, graded by `agent/predictions.py`: share of right verdicts, and size of the slack error.
  Compared on the same trials with a one-line rule that reads no report: slack of the earlier trial
  with the nearest clock, plus the clock difference. Doing no better than this rule means that the
  predictions show no understanding of the chip.
- Known limits: `gcd` is a public example of ORFS, so the model may have seen results about it. The
  bench and the question were written with the help of the same model, which knew the results of the
  others. One run only.

## LLM entrant, fastest chip: the results (2026-12-29, gcd-speed, 20 trials, one run)
2 valid, 18 infeasible, all 18 because of setup timing. DRC is 0 in all 20.

| Trial | Clock | Utilization | Density add-on | Cluster | Verdict | Setup slack | Predicted |
|-------|-------|-------------|----------------|---------|---------|-------------|-----------|
| t0082 (first) | 1.100 ns, 909 MHz | published | published | published | infeasible | -1.245 ns | -0.050 ns |
| t0084 | 2.450 ns, 408 MHz | published | published | published | valid | +0.020 ns | -0.040 ns |
| t0096 | 2.430 ns, 412 MHz | 40 | 0.05 | published | infeasible | -0.007 ns | -0.020 ns |
| t0100 (best) | 2.440 ns, 410 MHz | 42 | published | published | valid | +0.022 ns | -0.015 ns |

| Entrant | Best | Found at trial | Trials used |
|---------|------|----------------|-------------|
| Bisection | 2.427 ns, 412 MHz | 10 | 12 |
| LLM, one run | 2.440 ns, 410 MHz | 19 | 20 |
| Random, seed 1 | 2.452 ns, 408 MHz | 17 | 20 |
| TPE, seed 1 | 2.498 ns, 400 MHz | 3 | 20 |

Predictions, on the 19 trials where the one-line rule applies:

| | Right verdict | Slack error, median | Slack error, mean |
|---|---|---|---|
| LLM | 17 of 19 | 18 ps | 41 ps |
| One-line rule | 16 of 19 | 33 ps | 36 ps |

What this shows, and what it does not:
- The LLM does not beat bisection. The three best are within 25 ps, about the size of the jumps near
  the limit (see "Bisection, fastest chip"), so their order is not a solid ranking.
- It was at 2.45 ns after 3 trials, then gained 10 ps in 17. It asked for clocks close under its best
  valid one, where the result depends on small changes of placement.
- Verdicts say nothing here: it predicted "infeasible" 20 times out of 20. Always giving this answer
  scores the same 18 of 20. Its two valid chips were not foreseen.
- Slack: smaller median error than the rule, larger mean error. No clear winner.
- Its causes name real instances (95 of 95 are in the reports) and agree with the reports: the 16-bit
  subtract chain, then the output delay of 20 % of the period. Whether each cause is right was not
  graded: this is the job of milestone 5.
- Its first clock, 1.1 ns, is the one published by ORFS for `gcd`. Its text says so: it knew it.

20 answers for 20 trials, none sent back. List price of the calls: 1.87 USD, not billed.
Control: t0102 repeated t0100. Same DEF and netlist, byte for byte.

## riscv32i, fastest chip: the rules (2026-12-29, before the first run)
A small RISC-V core of ORFS (`designs/sky130hd/riscv32i`), task `riscv32i-speed`. Nothing has been
run yet: run time and memory are unknown.
- Goal, verdict and score as for `gcd-speed`. Limit per trial: 3600 s instead of 600 s.
- ORFS publishes no `autotuner.json` for this design. Clock: 3.0 to 12.0 ns, half to twice the
  published 6.0 ns. Utilization 20 to 50, density add-on 0 to 0.2, cluster 10 to 200: the ranges ORFS
  publishes for both `gcd` and `ibex`. Published settings: utilization 45, density add-on 0.2.
- First the published design, to check that the flow works and to measure its time. The number
  of trials per entrant is fixed after that, the same for all, and written here before they start.
- The published SDC has a mistake: `lappend $non_clock_inputs $input` (one `$` too many) leaves the
  list of inputs empty, so the inputs get no delay and paths from them are not checked.
  The file is kept as published, for a fair comparison.

Published design, t0103 (2026-12-29), 6.0 ns: infeasible. Setup slack -0.332 ns, hold +0.643 ns, 0 DRC
in the router and in KLayout, core 139360 um2, fmax 165 MHz. 7 min, of which 3 min 16 s of routing
and 1 min 33 s of KLayout DRC. Peak memory of the container: 1.4 GB.
The SDC mistake is confirmed by the log of the floorplan: "There are 65 input ports missing
set_input_delay". So a valid chip here is valid for the paths that are checked, not for the paths that
start at the inputs (instruction and data read from memory). To say with every result.

Budget, fixed before the first entrant: **12 trials each**, in this order: bisection, LLM, random
(seed 1), TPE (seed 1, 5 random then 7 chosen). 48 trials of 7 min make one night. t0103 belongs to
nobody, and no entrant is told about it. 12 steps of bisection bring 9 ns down to about 2 ps.

### Bisection on riscv32i: done (t0104 to t0115, 2026-12-29)
Best valid chip: t0113, 7.508 ns (133 MHz), setup +0.156 ns.
- **Slower is not always easier.** 7.500, 7.504 and 7.506 ns fail, 7.508 ns passes with 156 ps to spare, and
  7.535 ns has less margin than 7.517 ns. Bisection supposes the opposite. Its first trial (7.5 ns) failed, so
  it never tried anything faster: 7.508 ns is not proved to be the limit of the design.
- **Cause, read in the logs of all 16 chips so far.** OpenROAD repairs setup after the clock tree and again in
  global routing, with `-setup_margin 0`. If the estimated slack is positive, even by 7 ps, it changes nothing.
  If it is negative (clocks of 7.5 to 8.1 ns), changing 7 to 9 cells brings it to about +0.2 to +0.5 ns. Then the real wires
  cost 9 to 242 ps more than the last estimate (all chips).

| Trial | Clock | Slack before repair (clock tree) | Cells changed | After | Last estimate | Final | Verdict |
|---|---|---|---|---|---|---|---|
| t0104 | 7.500 | +0.043 | 0 | +0.043 | +0.108 | -0.113 | infeasible |
| t0114 | 7.504 | +0.025 | 0 | +0.025 | +0.058 | -0.029 | infeasible |
| t0115 | 7.506 | +0.022 | 0 | +0.022 | +0.088 | -0.030 | infeasible |
| t0113 | 7.508 | -0.045 | 7 | +0.220 | +0.226 | +0.156 | valid |
| t0107 | 8.062 | +0.007 | 0, then 8 in global routing | +0.007 | +0.511 | +0.502 | valid |

- ORFS has a setting for this margin (`SETUP_SLACK_MARGIN`). It is not among the settings of the entrants and
  stays out, the same for all. To try later, outside the comparison.
- Free control: the LLM started with the published design at 6.0 ns. t0116 has the same DEF and netlist, byte
  for byte, as t0103.

### LLM on riscv32i: done (t0116 to t0127, 2026-12-30, one run)
Best valid chip: t0127, 6.43 ns (156 MHz), setup +0.007 ns, utilization 42, density add-on 0.1, cluster 100.
Bisection has 7.508 ns (133 MHz).

| Trial | Clock | Utilization | Density add-on | Cluster | Verdict | Setup slack | Predicted |
|---|---|---|---|---|---|---|---|
| t0116 (first) | 6.00 | published | published | published | infeasible | -0.332 | infeasible, -0.200 |
| t0118 | 6.60 | 42 | published | published | infeasible | -0.005 | valid, +0.010 |
| t0119 (first valid) | 6.50 | 42 | 0.1 | published | valid | +0.009 | infeasible, -0.060 |
| t0121 | 6.40 | 42 | 0.1 | 100 | infeasible | -0.010 | infeasible, -0.070 |
| t0126 | 6.45 | 42 | 0.1 | 100 | valid | +0.008 | valid, +0.003 |
| t0127 (last, best) | 6.43 | 42 | 0.1 | 100 | valid | +0.007 | infeasible, -0.008 |

Predictions: 9 right verdicts of 12, the same as always answering "infeasible" (3 of the 12 are valid).
On the 11 trials where the one-line rule applies:

| | Right verdict | Slack error, median | Slack error, mean |
|---|---|---|---|
| LLM | 8 of 11 | 15 ps | 45 ps |
| One-line rule | 7 of 11 | 51 ps | 71 ps |

What this shows, and what it does not:
- On this design the LLM is 1.08 ns shorter than bisection, far more than the jumps seen near a limit.
  On `gcd` it was 13 ps behind. Part of the gap is the bad luck of bisection, which never looked below 7.5 ns.
- It started at the published clock, 6.0 ns. The model may know this public design. Nobody told it.
- It named the limiting path early (register file, ALU carry chain, output `aluout`), and that the output
  delay takes 20 % of the period. All 55 instance names it quotes are in the reports. Its causes were not graded.
- Whether its settings help, or only its clock: see the second check below.

Two runs decided now, before they start, after all entrants, outside the comparison (entrant `check`):
1. repeat the best chip of the four entrants, to compare DEF and netlist byte for byte;
2. published settings at 6.43 ns, the clock of t0127. If valid, the settings of the LLM were not needed.

### riscv32i: final table (2026-12-30, 48 trials, 5.3 h of runs)
| Entrant | Best valid | Found at trial | Valid of 12 |
|---|---|---|---|
| LLM, one run | 6.430 ns, 156 MHz (t0127) | 12 | 3 |
| TPE, seed 1 | 6.639 ns, 151 MHz (t0142) | 3 | 7 |
| Bisection | 7.508 ns, 133 MHz (t0113) | 10 | 9 |
| Random, seed 1 | 7.873 ns, 127 MHz (t0134) | 7 | 7 |

All 24 infeasible trials (22 of the entrants, t0103 and t0153) fail on setup timing. DRC is 0 everywhere.

The two checks decided in advance:
1. t0152 repeats t0127: same DEF and netlist, byte for byte.
2. t0153, published settings at 6.43 ns: infeasible, -0.167 ns, against +0.007 ns with the settings of the LLM.
   So at this clock its settings were needed. One clock, one run.

Reading:
- The best chip of TPE is its 3rd trial, one of the 5 drawn at random. None of its 7 chosen trials beat it, as on
  `gcd`. TPE needs more trials than this budget gives.
- The LLM is 0.21 ns ahead of a lucky draw and 1.08 ns ahead of bisection. It found its own first valid chip at
  trial 4 and used the 8 others within 0.15 ns of the limit. One run each, one seed each: the order may change.
- The repair rule above holds on all chips up to t0151: at both moments, no cell is changed when the
  estimated slack is positive, some are changed when it is negative.
- **Correction:** the real wires do not always cost time. From the last estimate to the final slack, the change goes
  from -0.241 to +0.078 ns, median -0.032 ns. The "9 to 242 ps more" above was for the first 16 chips only.

## ibex, fastest chip: the rules (draft 2026-12-29, fixed 2026-12-30 before the first entrant)
A 32-bit RISC-V core (`designs/sky130hd/ibex`), larger than `riscv32i`. Files read in the pinned image.
- Published design: clock 8.0 ns, utilization 50, density add-on 0.25, cluster size 20.
- **Two published values are outside the ranges ORFS publishes for the same design**: the tuner explores
  the clock from 9 to 16 ns and the density add-on from 0 to 0.2. With these ranges an entrant could not
  even repeat the published design. Ranges used: clock 4.0 to 16.0 ns (half the published clock, up to the end
  of the ORFS range), density add-on 0 to 0.25, utilization 20 to 50, cluster 10 to 200.
- The SDC uses `all_inputs -no_clocks`: the inputs get a delay, unlike `riscv32i`.
- Ready on the branch `ibex-speed` (38 tests pass, hashes checked in the image for the three designs, no chip run).
  Merged on 2026-12-30, after the last `riscv32i` trial. What it changed:
  - `scripts/run_orfs.sh` hashes `designs/src/$DESIGN`, but the sources of ibex are in `designs/src/ibex_sv`;
  - ibex has its own `fastroute.tcl`: hash it too, the config hash covers `config.mk` only;
  - task `ibex-speed`, its ranges, and tests.
- Goal, verdict, score, question to the LLM and code of the entrants as for `riscv32i-speed`. Limit: 3 h per trial.

Published design, t0154 (2026-12-30), 8.0 ns: infeasible. Setup slack -0.232 ns, hold +0.413 ns, 0 DRC in the
router and in KLayout, core 256926 um2, 643 mm of wires. 23 min, of which 3 min 24 s of KLayout DRC. Peak
memory of the container: 2.2 GB. After global routing 0.029 ns were missing; the real wires cost 0.203 ns more.

Budget, fixed before the first entrant: **12 trials each**, as for `riscv32i`. Order: LLM, bisection, TPE (seed 1,
5 random then 7 chosen), random (seed 1). The LLM goes first only because it uses the subscription, which is
free at night; no entrant sees the others. 12 trials take about 4 h 40, the four entrants about 19 h: this will not fit
in one night. An entrant that has started finishes its 12 trials, even if the computer stops in between. No
ranking before all four are done. t0154 belongs to nobody, and no entrant is told about it.

All four entrants are done (t0155 to t0203, 2026-12-31). Two runs outside the comparison (entrant `check`), the same two as
for `riscv32i`. They were written here one or two minutes after the first one started, long before any result:
1. repeat the best chip, t0163, to compare DEF and netlist byte for byte;
2. published settings at 10.2 ns, the clock of t0163. If valid, the settings of the LLM were not needed.

### ibex: final table (2026-12-31, 48 trials, 21.8 h of runs)
| Entrant | Best valid | Found at trial | Valid of 12 |
|---|---|---|---|
| LLM, one run | 10.200 ns, 98 MHz (t0163) | 8 | 3 |
| Bisection | 10.937 ns, 91 MHz (t0173) | 6 | 4 |
| TPE, seed 1 | 11.757 ns, 85 MHz (t0188) | 9 | 6 |
| Random, seed 1 | 11.819 ns, 85 MHz (t0193) | 2 | 6 |

All infeasible trials fail on setup timing only. DRC is 0 everywhere, hold is positive everywhere. t0159 was interrupted by
hand and does not count.

The two checks:
1. t0204 repeats t0163: same DEF and netlist, byte for byte.
2. t0205, published settings at 10.2 ns: infeasible, -0.700 ns, against +0.092 ns with the settings of the LLM.

Predictions of the LLM: 7 right verdicts of 12, while always answering "infeasible" gives 9. On the 11 trials where the one-line rule
applies: 7 right verdicts each, median slack error 152 ps for the LLM and 233 ps for the rule. All 55 instance names exist.

### The clock really met (2026-12-31, measured after the contest, it does not change the ranking)
The score is the clock asked for, if the chip meets it. `scripts/real_limit.sh` measures something else: the shortest clock that the
finished chip meets, with the same layout and the same wires. Only the timing tool runs, about 40 s per chip. Control on each chip: back at
the first clock, the slack must be the same. 102 chips measured, in `runs/limits/`.

| Entrant on `ibex` | Best clock really met | Asked for | Verdict in the contest |
|---|---|---|---|
| TPE | 8.10 ns, 123 MHz (t0191) | 6.979 ns | infeasible |
| Random | 8.17 ns, 122 MHz (t0192) | 7.061 ns | infeasible |
| LLM | 10.06 ns, 99 MHz (t0164) | 9.9 ns | infeasible |
| Bisection | 10.38 ns, 96 MHz (t0168) | 10.0 ns | infeasible |

- On `ibex`, the 10 chips asked for 8 ns or less all meet 8.10 to 8.49 ns. Every chip asked for 9.9 ns or more needs 10.06 ns
  or more. **The 13 fastest chips are all "infeasible".** With this measure the LLM would be third, not first.
- The LLM never asked for less than 9.9 ns, bisection for less than 10 ns: neither saw it. The rules did not push them to look.
- On `riscv32i` the LLM keeps its place, within 0.03 ns: 6.41 ns against 6.38 ns for TPE. But random gives 6.53 ns when asked for
  4.95 ns, and its best valid chip meets only 7.75 ns.
- Likely reason, not proven: with a large negative slack, OpenROAD resizes and buffers much more. The chips are bigger: t0191 has
  180982 um2 of cells, t0163 has 152027 um2.
- For a reward, later: score the clock really met. A pass or fail verdict on the clock asked for hides the best chips.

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
