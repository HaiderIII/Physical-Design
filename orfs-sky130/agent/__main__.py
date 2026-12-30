"""Run one trial by hand, or list them.

Usage: .venv/bin/python -m agent run [--core-utilization 40] [--place-density-lb-addon 0.1] [--cts-cluster-size 30]
       .venv/bin/python -m agent random --trials 20 --seed 1
       .venv/bin/python -m agent log
       .venv/bin/python -m agent --task gcd-speed random --trials 20 --seed 1
       .venv/bin/python -m agent --task gcd-speed bisect --trials 20
       .venv/bin/python -m agent --task gcd-speed tpe --trials 20 --seed 1
       .venv/bin/python -m agent --task gcd-speed llm --trials 20      (Claude subscription, no API key)
       .venv/bin/python -m agent --task gcd-speed predictions --entrant llm-opus-5-6
Tasks: "gcd", smallest core at a 2.5 ns clock; "gcd-speed", "riscv32i-speed" and "ibex-speed", shortest
clock period that is met.
"""
import argparse
import json
import sys
from dataclasses import asdict

from pydantic import ValidationError

from agent.bisection import bisect
from agent.llm_search import llm_search
from agent.log import LogError
from agent.metrics import score
from agent.models import SpeedParameters
from agent.predictions import grade
from agent.random_search import search
from agent.runner import Bench, Busy
from agent.search import NOT_COUNTED
from agent.tasks import TASKS
from agent.tpe_search import tpe_search


def show(record) -> str:
    m = record.metrics
    area = "" if m.core_area_um2 is None else f"core {m.core_area_um2:.0f} um2, setup {m.setup_ws_ns or 0:+.3f} ns" if m.setup_ws_ns is not None else ""
    settings = " ".join(record.parameters.make_args()) or "published settings"
    if record.task.goal == "speed":
        settings = f"clock={record.parameters.clock_ns:g} ns ({1000 / record.parameters.clock_ns:.0f} MHz) " + settings
    said = record.prediction
    foreseen = f"predicted {said.verdict} {said.setup_ws_ns:+.3f} ns" if said else ""
    return "  ".join(x for x in (record.trial, f"{record.verdict:10}", f"{record.seconds:6.1f} s", record.entrant, settings, area, foreseen, "; ".join(record.reasons)) if x)


def main() -> int:
    parser = argparse.ArgumentParser(prog="agent", description="Test bench for place-and-route settings")
    parser.add_argument("--task", choices=TASKS, default="gcd")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run one trial")
    for name, field in SpeedParameters.model_fields.items():
        kind = int if "int" in str(field.annotation) else float
        run.add_argument("--" + name.lower().replace("_", "-"), dest=name, type=kind, help=field.description.replace("%", "%%"))
    run.add_argument("--entrant", default="manual")
    run.add_argument("--timeout", type=float, help="seconds, instead of the limit of the task")
    chance = commands.add_parser("random", help="random search, the first reference")
    chance.add_argument("--trials", type=int, required=True)
    chance.add_argument("--seed", type=int, required=True)
    halves = commands.add_parser("bisect", help="bisection on the clock, the second reference")
    halves.add_argument("--trials", type=int, required=True, help="at most")
    learned = commands.add_parser("tpe", help="the search algorithm of AutoTuner, the third reference")
    learned.add_argument("--trials", type=int, required=True)
    learned.add_argument("--seed", type=int, required=True)
    model = commands.add_parser("llm", help="an LLM that reads the timing reports and predicts")
    model.add_argument("--trials", type=int, required=True)
    foreseen = commands.add_parser("predictions", help="how well an LLM entrant foresaw its results")
    foreseen.add_argument("--entrant", required=True)
    foreseen.add_argument("--json", action="store_true", help="for another program, such as the public site")
    commands.add_parser("log", help="list the trials, best valid one last")
    args = parser.parse_args()
    bench = Bench(TASKS[args.task])
    try:
        if args.command == "run":
            record = bench.run(bench.task.space(**{name: value for name in SpeedParameters.model_fields if (value := getattr(args, name)) is not None}), args.entrant, args.timeout)
            print(show(record))
            return 0 if record.verdict == "valid" else 1
        if args.command == "random":
            search(bench, args.seed, args.trials, lambda record: print(show(record), flush=True))
        if args.command == "bisect":
            bisect(bench, args.trials, lambda record: print(show(record), flush=True))
        if args.command == "tpe":
            tpe_search(bench, args.seed, args.trials, lambda record: print(show(record), flush=True))
        if args.command == "llm":
            llm_search(bench, args.trials, lambda record: print(show(record), flush=True))
        records = bench.log.records()
        if args.command == "predictions":
            grades = grade([r for r in records if r.entrant == args.entrant and r.task == bench.task and r.outcome not in NOT_COUNTED])
            print(json.dumps(asdict(grades)) if args.json else "\n".join(grades.lines()))
            return 0
    except (ValidationError, Busy, LogError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("stopped, the trial is in the log", file=sys.stderr)
        return 130
    for record in records:
        print(show(record))
    scored = [r for r in records if r.task == bench.task and score(r) is not None]
    if scored:
        print(f"best for {args.task}:", min(scored, key=score).trial)
    return 0


if __name__ == "__main__":
    sys.exit(main())
