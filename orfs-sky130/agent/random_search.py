"""Random search: the reference that any smarter entrant must beat with the same budget."""
import random

from agent.models import Parameters
from agent.runner import Bench
from agent.search import bounds, play


def draw(seed: int, count: int, space: type[Parameters] = Parameters) -> list[Parameters]:
    """The same seed always gives the same list, and a longer list starts with the shorter one."""
    generator, found = random.Random(seed), []
    while len(found) < count:
        values = {name: round(generator.uniform(low, high), 3) if isinstance(low, float) else generator.randint(low, high)
                  for name, (low, high) in bounds(space).items()}
        parameters = space(**values)
        if parameters not in found:
            found.append(parameters)
    return found


def search(bench: Bench, seed: int, count: int, tell=print) -> None:
    planned = draw(seed, count, bench.task.space)
    play(bench, f"random-seed{seed}", count, lambda done: planned[len(done)], tell)
