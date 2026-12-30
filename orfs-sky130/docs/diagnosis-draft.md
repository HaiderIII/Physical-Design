# Diagnosis benchmark: draft (2026-12-30)

Milestone 5. The owner approved starting it on 2026-12-30. Numbers marked "to measure"
are unknown.

## Question
The contest shows that the LLM can pick good settings. It does not show that it understands why a chip fails:
always answering "infeasible" scored as well as its verdicts. Here the cause is known, because we put it there.

## One case
1. Take a chip that is valid. Build it again with **one** known fault. Nothing else changes.
2. Check that the fault has a visible effect. A fault without effect is not a case, and this is written down.
3. Show the entrant the reports of the faulty chip only. It does not see the settings, the file names, the
   healthy chip, or that a fault was added.
4. It picks one cause from a closed list, quotes the lines that support it, and gives the setting it would change.
5. A program grades the answer. No LLM is the judge.

## Faults (settings checked in `variables.yaml` of the pinned image)
| Cause to find | How it is made | Expected sign, to measure |
|---|---|---|
| Clock too fast for the logic | shorter period in the SDC | setup fails, gate delay dominates |
| Repair switched off after the clock tree | `SKIP_CTS_REPAIR_TIMING=1` | setup fails, no cell resized |
| Repair stops too early | a clock such as t0114 (`riscv32i`) or t0155 (`ibex`) | small positive estimate, then a final failure |
| Too few metal layers | lower `MAX_ROUTING_LAYER` | congestion, routing errors, long wires |
| Bad clock tree | extreme `CTS_CLUSTER_SIZE` or `CTS_BUF_DISTANCE` | large skew |
| Core much too long and thin | extreme `CORE_ASPECT_RATIO` | long wires, wire delay dominates |
| Antenna repair switched off | `SKIP_ANTENNA_REPAIR=1` | antenna violations |
| Input delays missing in the SDC | the mistake already found in `riscv32i` | chip "valid", warning about inputs |
| **Nothing wrong** | a healthy chip | no sign: tests false alarms |

## Entrants
- Chance: one cause out of nine.
- A simple program, written before the LLM plays: a few thresholds on the same metrics.
- The LLM, same model and same rules as in the contest: no tool, no file, no memory.

If the simple program does as well as the LLM, the LLM adds nothing on these cases.

## Score
- Share of right causes, for each fault. An average alone would hide a fault that is never found.
- False alarms on healthy chips.
- Quotes: every quoted line must be in the reports.
- Repair: the change it proposes is run. Is the chip valid afterwards? This is the strongest proof, and it needs no
  opinion.

## Traps to avoid
- The reports must not give the answer away: some logs print the settings and the path of the run. What is shown is
  built from a list of allowed parts.
- The same model helped to write these cases. The simple program and the grading are fixed before the LLM plays.
- `gcd` is too small for some faults (few wires, a small clock tree). It needs one run per fault to know.

## Cost
On `gcd`, a chip takes about one minute: nine faults, three clocks or settings each, about half an hour. On `riscv32i`,
about 7 minutes per chip: about 3 hours.

## To decide by the owner
1. Is the list of faults right? Which one is missing from real work?
2. Start on `gcd`, on `riscv32i`, or on both?
3. May the LLM ask for one more report before it answers?

## What was really done (2026-12-30)
- Two causes were added while building: core too full, and clock latency forgotten for the outside. "Repair stops too early" was not used.
- The proposed change is recorded but **not run**, so the "Repair" score above does not exist yet.
- The first version is finished on `gcd` and `riscv32i`. Results: `docs/state.md`, milestone 5.
