# Agent brief

A prompt suggested by Mistral, to be given unchanged to several assistants,
followed by Claude's review of it. The employer name was removed because this
repository is public.

## Prompt (original, in French)

> **Contexte** : Je suis ingénieur junior en physical design, débutant en IA. En parallèle de mon travail, je construis un agent IA capable de piloter OpenROAD (flow open-source RTL→GDS) pour automatiser le physical design et optimiser le PPA. Le concept : une boucle où le LLM lit les rapports QoR (WNS, TNS, area, power, DRC), choisit une action paramétrique (tuner le CTS, la densité de placement, les couches de routing, le resizer) et le score QoR sert de reward. Le LLM ne réécrit pas le RTL.
>
> **Environnement** : Lenovo IdeaPad, Ryzen 7 4800U (8 cores/16 threads), 16 Go RAM, Ubuntu 26.04, Docker. LLM via API (Mistral), pas de GPU local. Designs cibles : GCD, SERV, ChaCha20, puis Ibex, sur PDK sky130.
>
> **Ta mission** : propose l'architecture détaillée de la boucle d'agent, avec :
> 1. Le format exact des messages que l'agent envoie au LLM (prompt system + prompt utilisateur avec les métriques) ;
> 2. Le schéma des outils (tool-calling) : liste des fonctions, paramètres, garde-fous ;
> 3. La gestion des échecs (run qui crash, flow qui diverge, action invalide) ;
> 4. Le code de départ : la structure de la boucle principale en Python, en 100 lignes max, prête à compléter.
>
> **Contraintes** : Python 3.11 + pydantic, code fault-tolerant, chaque action doit être réversible et journalisée. Sois concret et précis : pas de généralités, du code et des choix assumés. Si une approche est moins bonne qu'une autre, dis-le et justifie.

Suggested follow-up: "La première exécution donne un WNS de -0.4 ns sur
ChaCha20, que fais-tu ?"

## Review (Claude, 2026-12-29)

ORFS facts below were read in its `master` branch (commit `f3fee266`) on that
date. The pinned image may differ slightly.

### Keep
- The LLM picks bounded parameters and never edits the RTL.
- Every action is validated and logged.
- Start with `gcd`.

### Change
1. **Run the flow first.** No design has completed a run here. An agent cannot
   be debugged on top of an untested flow.
2. **Add a baseline.** ORFS ships AutoTuner, and `gcd` already has an
   `autotuner.json` with parameter ranges. The agent is only useful if it beats
   random search and AutoTuner with the same number of runs.
3. **Call it a score, not a reward.** Nothing is trained: this is black-box
   optimisation guided by an LLM. Treat DRC errors and failed runs as hard
   constraints, then rank the valid runs. A single weighted sum lets the agent
   trade a DRC error for some area.
4. **Fix the clock and the RTL.** AutoTuner can vary the clock period. The agent
   must not, or it can "fix" timing by relaxing the target.
   Since 2026-12-29 this holds for the area goal only. With the speed goal (`gcd-speed`), the
   agent picks the clock: a relaxed clock gives a worse score.
5. **Reversible means isolated.** Give each trial its own `FLOW_VARIANT` and
   never modify an old one. Undoing is then choosing another parent.
6. **Read JSON, not logs.** `make metadata-generate` writes
   `reports/<platform>/<design>/<variant>/metadata.json`, with keys such as
   `finish__timing__setup__ws` and `finish__timing__setup__tns`. The file is not
   called `metrics.json`. Avoid plain `make metadata`: it also runs a check
   against an online dashboard.
7. **Change the design order.** `gcd`, `riscv32i` and `ibex` have a sky130hd
   configuration in ORFS. SERV and ChaCha20 do not: their RTL, `config.mk` and
   SDC must be written first. Suggested order: `gcd`, `riscv32i`, `ibex`, then
   SERV and ChaCha20.
8. **Keep the LLM provider replaceable**, to compare models on the same trials.

### First set of actions

| Parameter | Earliest stage to rerun |
|-----------|-------------------------|
| `CORE_UTILIZATION` | floorplan |
| `PLACE_DENSITY_LB_ADDON` | floorplan |
| `SETUP_SLACK_MARGIN`, `HOLD_SLACK_MARGIN` | floorplan |
| `TNS_END_PERCENT` | place |
| `CTS_CLUSTER_SIZE`, `CTS_CLUSTER_DIAMETER` | cts |

`gcd` has published ranges for the utilisation, density and CTS parameters. Leave
the routing layers out at first: they affect most stages and make results harder
to interpret.

### About the "-0.4 ns" question
A good answer asks for information before acting: the clock period, whether it is
setup or hold, at which stage the slack degrades, how many endpoints fail (TNS),
and whether the critical path is dominated by logic or by wires. -0.4 ns is minor
on a 10 ns clock and severe on a 1 ns clock. If the logic alone exceeds the
period after synthesis, no placement or CTS setting will recover it.

### About the comparison
One answer per model is weak evidence. Compare the best valid result after the
same number of runs, from the same starting point, over several repetitions.
