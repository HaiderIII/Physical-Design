"""The loop shared by every entrant that proposes one trial after another."""
from collections.abc import Callable

from agent.models import Parameters, Record
from agent.runner import Bench

# These trials say nothing about the settings, so they do not use the budget.
NOT_COUNTED = {"environment", "interrupted"}
# From the trials already counted to the next settings. None: nothing left to try.
Propose = Callable[[list[Record]], Parameters | None]


def bounds(space: type[Parameters]) -> dict[str, tuple]:
    """Lowest and highest value of each setting, both allowed."""
    return {name: (next(m.ge for m in field.metadata if hasattr(m, "ge")), next(m.le for m in field.metadata if hasattr(m, "le")))
            for name, field in space.model_fields.items()}


def play(bench: Bench, entrant: str, count: int, propose: Propose, tell=print, notes: dict | None = None) -> None:
    """At most `count` trials. After a stop, the same command goes on from there.

    `propose` may fill `notes` with what an LLM entrant adds to the record of the trial.
    """
    while True:
        done = [r for r in bench.log.records() if r.entrant == entrant and r.task == bench.task and r.outcome not in NOT_COUNTED]
        parameters = propose(done) if len(done) < count else None
        if parameters is None:
            return
        record = bench.run(parameters, entrant, **(notes or {}))
        tell(record)
        if record.outcome in NOT_COUNTED:
            raise RuntimeError("the machine is not ready: " + "; ".join(record.reasons))
