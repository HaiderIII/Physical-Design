"""Random search: the reference that any smarter entrant must beat with the same budget."""
import random

from agent.models import Parameters
from agent.runner import Bench

# These trials say nothing about the settings, so they do not use the budget.
NOT_COUNTED = {"environment", "interrupted"}


def draw(seed: int, count: int, space: type[Parameters] = Parameters) -> list[Parameters]:
    """The same seed always gives the same list, and a longer list starts with the shorter one."""
    generator, found = random.Random(seed), []
    while len(found) < count:
        values = {}
        for name, field in space.model_fields.items():
            low = next(m.ge for m in field.metadata if hasattr(m, "ge"))
            high = next(m.le for m in field.metadata if hasattr(m, "le"))
            values[name] = round(generator.uniform(low, high), 3) if "float" in str(field.annotation) else generator.randint(low, high)
        parameters = space(**values)
        if parameters not in found:
            found.append(parameters)
    return found


def search(bench: Bench, seed: int, count: int, tell=print) -> None:
    """Runs what is left of the list. After a stop, the same command goes on from there."""
    entrant = f"random-seed{seed}"
    done = [r for r in bench.log.records() if r.entrant == entrant and r.task == bench.task and r.outcome not in NOT_COUNTED]
    for parameters in draw(seed, count, bench.task.space)[len(done):]:
        record = bench.run(parameters, entrant)
        tell(record)
        if record.outcome in NOT_COUNTED:
            raise RuntimeError("the machine is not ready: " + "; ".join(record.reasons))
