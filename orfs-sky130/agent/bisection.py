"""Bisection on the clock: the second reference, and the cheapest idea that uses the answers.

The other settings stay the published ones. It starts from the whole published range of the
clock and knows nothing of earlier trials. A valid trial moves the slow end, any other verdict
moves the fast end. It stops when the two ends are 1 ps apart, or when the budget is used.
It assumes that a slower clock is never harder, which is not exactly true near the limit.
"""
from agent.models import Record, SpeedParameters
from agent.random_search import NOT_COUNTED
from agent.runner import Bench

ENTRANT = "bisection"


def next_clock(records: list[Record]) -> float | None:
    """The clock to try after these trials, in ns. None when the range is down to 1 ps."""
    field = SpeedParameters.model_fields["clock_ns"]
    fast = round(1000 * next(m.ge for m in field.metadata if hasattr(m, "ge")))
    slow = round(1000 * next(m.le for m in field.metadata if hasattr(m, "le")))
    for record in records:
        middle = (fast + slow) // 2
        if record.parameters != SpeedParameters(clock_ns=middle / 1000):
            raise RuntimeError(f"{record.trial} is not the next step of this bisection")
        fast, slow = (fast, middle) if record.verdict == "valid" else (middle, slow)
    return (fast + slow) // 2 / 1000 if slow - fast > 1 else None


def bisect(bench: Bench, count: int, tell=print) -> None:
    """At most `count` trials. After a stop, the same command goes on from there."""
    if bench.task.goal != "speed":
        raise RuntimeError("bisection moves the clock, so it needs a speed task such as gcd-speed")
    while True:
        done = [r for r in bench.log.records() if r.entrant == ENTRANT and r.task == bench.task and r.outcome not in NOT_COUNTED]
        clock = next_clock(done)
        if clock is None or len(done) >= count:
            return
        record = bench.run(SpeedParameters(clock_ns=clock), ENTRANT)
        tell(record)
        if record.outcome in NOT_COUNTED:
            raise RuntimeError("the machine is not ready: " + "; ".join(record.reasons))
