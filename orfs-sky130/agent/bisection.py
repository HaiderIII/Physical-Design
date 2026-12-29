"""Bisection on the clock: the second reference, and the cheapest idea that uses the answers.

The other settings stay the published ones. It starts from the whole published range of the
clock and knows nothing of earlier trials. A valid trial moves the slow end, any other verdict
moves the fast end. It stops when the two ends are 1 ps apart, or when the budget is used.
It assumes that a slower clock is never harder, which is not exactly true near the limit.
"""
from agent.models import Record, SpeedParameters
from agent.runner import Bench
from agent.search import bounds, play

ENTRANT = "bisection"


def next_clock(records: list[Record], space: type[SpeedParameters] = SpeedParameters) -> float | None:
    """The clock to try after these trials, in ns. None when the range is down to 1 ps."""
    fast, slow = (round(1000 * end) for end in bounds(space)["clock_ns"])
    for record in records:
        middle = (fast + slow) // 2
        if record.parameters != space(clock_ns=middle / 1000):
            raise RuntimeError(f"{record.trial} is not the next step of this bisection")
        fast, slow = (fast, middle) if record.verdict == "valid" else (middle, slow)
    return (fast + slow) // 2 / 1000 if slow - fast > 1 else None


def bisect(bench: Bench, count: int, tell=print) -> None:
    if bench.task.goal != "speed":
        raise RuntimeError("bisection moves the clock, so it needs a speed task such as gcd-speed")

    def propose(done):
        clock = next_clock(done, bench.task.space)
        return None if clock is None else bench.task.space(clock_ns=clock)
    play(bench, ENTRANT, count, propose, tell)
