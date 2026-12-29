"""An LLM as an entrant. It reads its own trials, states a cause, predicts, then picks settings.

It plays by the rules of every other entrant: same settings, same ranges, same judge, same number
of trials. It never sees the trials of the others. Each call starts from nothing: the question
holds all the model knows. What it predicts is logged with the trial and graded by
agent/predictions.py, because a good chip found by luck does not show understanding.
"""
import json
from pathlib import Path
from typing import Callable

from pydantic import BaseModel, ValidationError

from agent.claude_cli import Answer, ask
from agent.metrics import score
from agent.models import Parameters, Prediction, Record
from agent.runner import Bench
from agent.search import bounds, play

MODEL = "claude-opus-5-6"
EFFORT = "medium"  # the default of this model
PROMPT_VERSION = "1"
ATTEMPTS = 3  # calls for one trial, when an answer breaks the rules
Ask = Callable[[str, str, dict, str, str], Answer]

SYSTEM = """You choose the settings of a digital place-and-route flow (OpenROAD-flow-scripts), one trial after another.

Goal: the shortest clock period among your valid trials, with a fixed number of trials.
A trial is valid when the flow ends, setup slack and hold slack are both zero or more, and there is no DRC error.
The score of a valid trial is the clock period you asked for. Slack that is left over earns nothing.
The flow is deterministic: the same settings always give the same chip, so repeating a trial is refused.

Before each trial, answer with:
- cause: what limits the speed of your latest chip, from its timing report. On the first trial, what you expect to limit it.
- evidence: up to 5 instance names copied exactly from the timing reports you were shown, that support the cause. Empty when no report was shown.
- change: what you change for the next trial, and the effect you expect.
- the settings of the next trial.
- predicted_verdict and predicted_setup_slack_ns: the result you really expect for that trial.

Your predictions are graded apart from the chips. A trial that you expect to fail is allowed: say so in the prediction."""


def schema(space: type[Parameters]) -> dict:
    def text(what):
        return {"type": "string", "description": what}
    settings = {}
    for name, (low, high) in bounds(space).items():
        field = space.model_fields[name]
        kind = "number" if isinstance(low, float) else "integer"
        settings[name] = {"type": kind if field.is_required() else [kind, "null"],
                          "description": f"{field.description} From {low} to {high}." + ("" if field.is_required() else " null keeps the published setting.")}
    fields = {"cause": text("At most 600 characters."), "evidence": {"type": "array", "items": {"type": "string"}},
              "change": text("At most 600 characters."), "settings": {"type": "object", "properties": settings, "required": list(settings), "additionalProperties": False},
              "predicted_verdict": {"type": "string", "enum": ["valid", "infeasible"], "description": "infeasible: negative slack or DRC errors."},
              "predicted_setup_slack_ns": {"type": "number", "description": "Worst setup slack at the end of the flow, in ns. Negative when setup fails."}}
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def timing_report(reports: Path) -> str:
    """The summary and the worst setup paths of 6_finish.rpt, as OpenROAD wrote them."""
    try:
        lines = (reports / "6_finish.rpt").read_text().splitlines()
    except OSError:
        return ""
    kept, inside = [], False
    wanted = ("report_tns", "report_wns", "report_worst_slack", "report_clock_min_period", "report_clock_skew", "report_checks -path_delay max")
    for line in lines:
        if line.startswith("finish "):
            inside = line.removeprefix("finish ") in wanted
        if inside and not line.startswith(("=====", "-----")):
            kept.append(line.rstrip())
    return "\n".join(kept).strip()


def describe(record: Record, number: int) -> str:
    m = record.metrics
    values = {"setup slack": (m.setup_ws_ns, "ns"), "total negative setup slack": (m.setup_tns_ns, "ns"), "hold slack": (m.hold_ws_ns, "ns"),
              "router DRC errors": (m.router_drc, ""), "KLayout DRC errors": (m.klayout_drc, ""), "core area": (m.core_area_um2, "um2"),
              "cell area": (m.cell_area_um2, "um2"), "wire length": (m.wirelength_um, "um"), "power": (m.power_w, "W")}
    settings = ", ".join(f"{name}={'published' if value is None else f'{value:g}'}" for name, value in record.parameters.model_dump().items())
    measures = ", ".join(f"{name} {value:.4g} {unit}".rstrip() for name, (value, unit) in values.items() if value is not None)
    said = record.prediction
    expected = f"\n  you predicted: {said.verdict}, setup slack {said.setup_ws_ns:g} ns" if said else ""
    return f"Trial {number}: {settings}\n  result: {record.verdict}" + (f" ({'; '.join(record.reasons)})" if record.reasons else "") + (f"\n  {measures}" if measures else "") + expected


def question(bench: Bench, done: list[Record], count: int) -> str:
    task = bench.task
    parts = [f"Design: {task.design}. Technology: {task.platform}. This is trial {len(done) + 1} of {count}.",
             "The published settings are in the config.mk of this design in OpenROAD-flow-scripts. Timing constraints, where {clock} is your clock period:\n" + task.sdc_template.strip()]
    if not done:
        parts.append("No trial has been run yet.")
        return "\n\n".join(parts)
    parts.append("Your trials so far:\n" + "\n".join(describe(record, n) for n, record in enumerate(done, 1)))
    shown = {len(done): "latest trial"}
    valid = [n for n, record in enumerate(done, 1) if score(record) is not None]
    if valid:
        best = min(valid, key=lambda n: score(done[n - 1]))
        parts.append(f"Best valid trial so far: trial {best}.")
        shown[best] = "latest trial and best valid trial" if best == len(done) else "best valid trial"
    else:
        parts.append("No valid trial so far.")
    for number, label in shown.items():
        report = timing_report(bench._folder("reports", done[number - 1].trial))
        parts.append(f"Timing report of trial {number} ({label}):\n" + (report or "not available, the flow did not reach the end"))
    return "\n\n".join(parts)


def understand(data, space: type[Parameters], done: list[Record], shown: str) -> tuple[Parameters, Prediction]:
    """The settings and the prediction, or a ValueError that says what is wrong."""
    if not isinstance(data, dict) or not isinstance(data.get("settings"), dict):
        raise ValueError("the answer does not have the requested fields")
    settings = {name: round(value, 3) if isinstance(value, float) else value for name, value in data["settings"].items()}
    parameters = space(**settings)
    evidence = data.get("evidence")
    words = set(shown.replace("/", " ").split()) | set(shown.split()) | {word.rpartition("/")[0] for word in shown.split()}
    prediction = Prediction(cause=data.get("cause"), change=data.get("change"), verdict=data.get("predicted_verdict"),
                            setup_ws_ns=data.get("predicted_setup_slack_ns"), evidence=evidence,
                            evidence_found=sum(name in words for name in evidence) if isinstance(evidence, list) else 0)
    for number, record in enumerate(done, 1):
        if record.parameters == parameters:
            raise ValueError(f"trial {number} already used these settings and would give the same chip")
    return parameters, prediction


def readable(error: ValueError) -> str:
    if isinstance(error, ValidationError):
        return "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())
    return str(error)


class Saved(BaseModel):
    """What was asked and answered for one trial. Stays in runs/, which is never published."""
    question: str
    attempts: list[dict]


def llm_search(bench: Bench, count: int, tell=print, ask: Ask = ask, model: str = MODEL, effort: str = EFFORT) -> None:
    if bench.task.goal != "speed":
        raise RuntimeError("the question is about the clock, so it needs a speed task such as gcd-speed")
    entrant = "llm-" + model.removeprefix("claude-")
    folder = bench.runs / "llm" / bench.task.platform / bench.task.design / entrant
    notes: dict = {}

    def propose(done: list[Record]) -> Parameters:
        asked = question(bench, done, count)
        path = folder / f"{len(done) + 1:02d}.json"
        # An answer already given is kept: stopping and starting again must not give a second choice.
        saved = Saved.model_validate_json(path.read_text()) if path.exists() else Saved(question=asked, attempts=[])
        if saved.question != asked:
            raise RuntimeError(f"{path} belongs to other trials")
        while True:
            errors = []
            for attempt in saved.attempts:
                try:
                    parameters, prediction = understand(attempt["data"], bench.task.space, done, asked)
                except ValueError as error:
                    errors.append(readable(error))
                    continue
                notes.clear()
                notes.update(model=attempt["model"], prompt_version=PROMPT_VERSION, prediction=prediction,
                             api_cost_usd=round(sum(a["list_price_usd"] for a in saved.attempts), 4))
                return parameters
            if len(errors) >= ATTEMPTS:
                raise RuntimeError(f"no usable answer after {ATTEMPTS} calls: {errors[-1]}")
            again = "".join(f"\n\nYour answer {n} was refused: {error}" for n, error in enumerate(errors, 1))
            answer = ask(SYSTEM, asked + again, schema(bench.task.space), model, effort)
            saved.attempts.append({"data": answer.data, "model": answer.model, "list_price_usd": answer.list_price_usd})
            folder.mkdir(parents=True, exist_ok=True)
            draft = path.with_suffix(".tmp")
            draft.write_text(json.dumps(saved.model_dump(), ensure_ascii=False, indent=1))
            draft.replace(path)

    play(bench, entrant, count, propose, tell, notes)
