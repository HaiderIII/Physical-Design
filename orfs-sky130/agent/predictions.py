"""Did the entrant foresee its results? Graded apart from the chips it found.

The predictions are compared with a rule of one line, which reads no report: take the earlier
trial with the nearest clock (the latest one if two are as near), and add the clock difference to
its setup slack. An entrant that understands the chip must do better than this rule. The first
trial has no earlier one, so the comparison leaves it out.
"""
from dataclasses import dataclass
from statistics import mean, median

from agent.models import Record


@dataclass(frozen=True)
class Grade:
    trials: int  # trials with a prediction
    verdicts_right: int
    slack_errors_ns: list[float]  # size of the error, for every trial with a known setup slack
    compared: int  # trials where the rule can be used too
    entrant_right: int
    rule_right: int
    entrant_errors_ns: list[float]
    rule_errors_ns: list[float]
    names: int  # instance names quoted as evidence
    names_found: int  # those that are really in the reports shown

    def lines(self) -> list[str]:
        def share(part, whole):
            return f"{part}/{whole}" + (f" ({100 * part / whole:.0f} %)" if whole else "")

        def size(errors):
            return f"median {1000 * median(errors):.0f} ps, mean {1000 * mean(errors):.0f} ps" if errors else "unknown"
        return [f"verdict foreseen: {share(self.verdicts_right, self.trials)}", f"setup slack error: {size(self.slack_errors_ns)}",
                f"on the {self.compared} trials where the one-line rule applies:",
                f"  entrant: verdict {share(self.entrant_right, self.compared)}, slack error {size(self.entrant_errors_ns)}",
                f"  rule:    verdict {share(self.rule_right, self.compared)}, slack error {size(self.rule_errors_ns)}",
                f"instance names quoted that are in the reports: {share(self.names_found, self.names)}"]


def rule(earlier: list[Record], clock_ns: float) -> float | None:
    known = [r for r in earlier if r.metrics.setup_ws_ns is not None]
    if not known:
        return None
    near = min(reversed(known), key=lambda r: abs(r.parameters.clock_ns - clock_ns))
    return near.metrics.setup_ws_ns + clock_ns - near.parameters.clock_ns


def grade(records: list[Record]) -> Grade:
    """`records`: the counted trials of one entrant, in order."""
    right, errors, both, entrant_right, rule_right, entrant_errors, rule_errors = 0, [], 0, 0, 0, [], []
    said = [r for r in records if r.prediction]
    for place, record in enumerate(records):
        if record.prediction is None:
            continue
        good, slack = record.prediction.verdict == record.verdict, record.metrics.setup_ws_ns
        error = None if slack is None else abs(record.prediction.setup_ws_ns - slack)
        right += good
        errors += [] if error is None else [error]
        guess = rule(records[:place], record.parameters.clock_ns)
        if guess is None:
            continue
        both += 1
        entrant_right += good
        rule_right += ("valid" if guess >= 0 else "infeasible") == record.verdict
        if error is not None:
            entrant_errors.append(error)
            rule_errors.append(abs(guess - slack))
    return Grade(len(said), right, errors, both, entrant_right, rule_right, entrant_errors, rule_errors,
                 sum(len(r.prediction.evidence) for r in said), sum(r.prediction.evidence_found for r in said))
