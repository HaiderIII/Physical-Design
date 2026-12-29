"""TPE: the search algorithm AutoTuner uses by default, in this test bench.

AutoTuner calls hyperopt through Ray. Here hyperopt is called directly, with the same version,
the same options and the same ranges, on the settings every other entrant has. Two differences:
- AutoTuner draws its first 20 trials at random. With a budget of 20 it would learn nothing, so
  STARTUP is 5 here.
- AutoTuner minimises "period minus slack". docs/plan.md does not use that score, so a valid
  trial counts for its period, and any other one is worse than every valid trial.
"""
import logging

import numpy as np
from hyperopt import Trials, hp, tpe
from hyperopt.base import JOB_STATE_DONE, STATUS_OK, Domain

from agent.metrics import score
from agent.models import Parameters, Record
from agent.runner import Bench
from agent.search import bounds, play

STARTUP = 5
GAMMA = 0.25  # the value Ray gives to hyperopt
logging.getLogger("hyperopt").setLevel(logging.WARNING)


def loss(record: Record) -> float:
    """Smaller is better. Late chips are ranked by how late they are."""
    if record.verdict == "valid":
        return score(record)
    slowest = bounds(type(record.parameters))["clock_ns"][1]
    m = record.metrics
    if record.verdict == "infeasible" and not m.router_drc and not m.klayout_drc:
        return slowest + max(-m.setup_ws_ns, -m.hold_ws_ns)
    return 3 * slowest  # nothing usable, or DRC errors


def next_parameters(records: list[Record], seed: int, space: type[Parameters]) -> Parameters:
    """Replays the search on the logged trials, then gives the next one. Same log, same answer."""
    ranges = bounds(space)
    domain = Domain(lambda _: 0, {name: hp.uniform(name, low, high) if isinstance(low, float) else hp.uniformint(name, low, high)
                                  for name, (low, high) in ranges.items()})
    trials, seeds = Trials(), np.random.RandomState(seed)
    for record in [*records, None]:
        doc = tpe.suggest(trials.new_trial_ids(1), domain, trials, int(seeds.randint(2**31 - 1)), n_startup_jobs=STARTUP, gamma=GAMMA)[0]
        chosen = {name: doc["misc"]["vals"][name][0] for name in ranges}
        parameters = space(**{name: round(float(value), 3) if isinstance(ranges[name][0], float) else int(value) for name, value in chosen.items()})
        if record is None:
            return parameters
        if record.parameters != parameters:
            raise RuntimeError(f"{record.trial} is not the next step of this search")
        doc["result"], doc["state"] = {"status": STATUS_OK, "loss": loss(record)}, JOB_STATE_DONE
        trials.insert_trial_docs([doc])
        trials.refresh()


def tpe_search(bench: Bench, seed: int, count: int, tell=print) -> None:
    if bench.task.goal != "speed":
        raise RuntimeError("this search ranks chips by clock, so it needs a speed task such as gcd-speed")
    play(bench, f"tpe-seed{seed}", count, lambda done: next_parameters(done, seed, bench.task.space), tell)
