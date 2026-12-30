"""Asks each entrant for the cause of each chip, and grades the answers. No LLM is the judge.

Usage: python3 -m diagnosis.quiz rules [design]       the simple program (free, answers again each time)
       python3 -m diagnosis.quiz llm [design] [n]     the LLM, n answers per chip (default 1); run again to resume
       python3 -m diagnosis.quiz score [design]       table of right causes, false alarms and quotes
Answers: runs/diagnosis/answers.jsonl, one line each, with the exact text shown (its hash).
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from agent.claude_cli import Unavailable, ask
from diagnosis import rules
from diagnosis.build import OUT
from diagnosis.evidence import evidence, finished
from diagnosis.faults import CASES
from diagnosis.signs import read as measures

MODEL, EFFORT, AT_ONCE = "claude-opus-5-6", "high", 3
ANSWERS = OUT / "answers.jsonl"
CAUSES = {
    "none": "nothing is wrong: the chip and its constraints are sound",
    "clock_too_fast": "the clock period asked for is too short for this logic",
    "repair_off": "the flow did not repair timing (resize cells, insert buffers) after the clock tree",
    "bad_clock_tree": "the clock tree is badly built",
    "too_few_layers": "the router was given too few metal layers",
    "core_too_long": "the core is much too long and thin",
    "core_too_full": "the core is too full of cells",
    "antenna_repair_off": "antenna violations were neither looked for nor repaired",
    "input_delays_missing": "the constraints give no arrival time for the input signals",
    "io_latency_missing": "the constraints forget that the clock also takes time to reach the circuits outside the chip",
}
SYSTEM = """You are a physical design engineer. You read the reports of one chip made with OpenROAD and SKY130 cells, and you say \
what is wrong with it. The chip has exactly one problem from the list, or none. Judge only from the reports. A chip that \
meets timing can still have a problem, and a chip can also be sound. The reports are extracts: "(the log has no such line)" means \
that the flow wrote no line of this kind.

Causes:
""" + "\n".join(f"- {name}: {meaning}" for name, meaning in CAUSES.items()) + """

Answer with:
- cause: one name from the list;
- quotes: 1 to 4 lines copied exactly from the reports, the ones that prove this cause best;
- change: one sentence, what you would change to repair the chip, or "nothing";
- sure: your confidence that the cause is right, from 0 to 100."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cause", "quotes", "change", "sure"], "properties": {
    "cause": {"type": "string", "enum": list(CAUSES)}, "quotes": {"type": "array", "items": {"type": "string"}},
    "change": {"type": "string"}, "sure": {"type": "integer"}}}


def plain(text):
    return " ".join(text.split())


def grade(case, text, cause, quotes):
    """A quote counts only if all its words are in the text shown, in the same order."""
    shown = plain(text)
    real = [bool(plain(q)) and plain(q) in shown for q in quotes]
    return {"right": cause == case.fault, "quotes_real": sum(real), "quotes_given": len(quotes)}


def harmful(case):
    """The chip is not valid, or its constraints lie. The other faults leave a trace but the chip works all the same."""
    data = measures(case.id)["data"]
    bad = min(data["finish__timing__setup__ws"], data["finish__timing__hold__ws"]) < 0 or any(
        data.get(key) for key in ("detailedroute__route__drc_errors", "detailedroute__antenna__violating__nets",
                                  "finish__timing__drv__max_slew", "finish__timing__drv__max_cap"))
    return bool(bad) or case.fault in ("input_delays_missing", "io_latency_missing")


def questions(design):
    """The finished chips. A faulty chip with the same reports as a sound one is left out: nobody could answer."""
    cases = [c for c in CASES if c.design == design and not c.also and finished(c)]
    sound = {evidence(c) for c in cases if c.fault == "none"}
    lost = [c.id for c in cases if c.fault != "none" and evidence(c) in sound]
    if lost:
        print("left out, same reports as a sound chip:", ", ".join(lost))
    return [c for c in cases if c.id not in lost]


def read():
    return [json.loads(line) for line in ANSWERS.read_text().splitlines()] if ANSWERS.exists() else []


def save(case, entrant, text, given):
    record = {"case": case.id, "design": case.design, "truth": case.fault, "entrant": entrant,
              "shown_sha256": hashlib.sha256((SYSTEM + text).encode()).hexdigest(), **given, **grade(case, text, given["cause"], given["quotes"])}
    with open(ANSWERS, "a") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"{case.id:14} {case.fault:21} -> {given['cause']:21} {'ok' if record['right'] else 'WRONG'}", flush=True)


def play_llm(cases, times):
    entrant = f"llm-{MODEL.removeprefix('claude-')}"
    done = [r["case"] for r in read() if r["entrant"] == entrant]
    todo = [c for c in cases for _ in range(times - done.count(c.id))]

    def one(case):
        text = evidence(case)
        said = ask(SYSTEM, text, SCHEMA, MODEL, EFFORT).data
        if not isinstance(said, dict) or said.get("cause") not in CAUSES or not isinstance(said.get("quotes"), list):
            said = {"cause": "no usable answer", "quotes": [], "change": "", "sure": 0}
        save(case, entrant, text, {k: said.get(k) for k in ("cause", "quotes", "change", "sure")})

    with ThreadPoolExecutor(AT_ONCE) as pool:
        for job in [pool.submit(one, c) for c in todo]:
            try:
                job.result()
            except Unavailable as problem:
                pool.shutdown(cancel_futures=True)
                sys.exit(f"stopped, run again later: {problem}")


def score(cases):
    known = {c.id for c in cases}
    group = {c.id: "sound chip" if c.fault == "none" else "harmful fault" if harmful(c) else "harmless fault" for c in cases}
    records = [r for r in read() if r["case"] in known]
    for entrant in sorted({r["entrant"] for r in records}):
        mine = [r for r in records if r["entrant"] == entrant]
        print(f"\n{entrant}: {sum(r['right'] for r in mine)} right of {len(mine)}, "
              f"quotes found in the reports {sum(r['quotes_real'] for r in mine)}/{sum(r["quotes_given"] for r in mine)}")
        for name in ("sound chip", "harmful fault", "harmless fault"):
            rows = [r["right"] for r in mine if group[r["case"]] == name]
            print(f"  {name + ':':16} {sum(rows)}/{len(rows)}")
        for fault in CAUSES:
            rows = [r for r in mine if r["truth"] == fault]
            if rows:
                wrong = [f"{r['case']} -> {r['cause']}" for r in rows if not r["right"]]
                print(f"  {fault:21} {sum(r['right'] for r in rows)}/{len(rows)}  {', '.join(wrong)}")
    print(f"\nchance: 1 right of {len(CAUSES)} on average")


def main(argv):
    action, design = argv[0], argv[1] if len(argv) > 1 else "gcd"
    cases = questions(design)
    if action == "rules":
        old = [r for r in read() if not (r["entrant"] == "rules" and r["design"] == design)]
        ANSWERS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in old))
        for case in cases:
            text = evidence(case)
            cause, quotes = rules.answer(text)
            save(case, "rules", text, {"cause": cause, "quotes": quotes})
    elif action == "llm":
        play_llm(cases, int(argv[2]) if len(argv) > 2 else 1)
    score(cases)


if __name__ == "__main__":
    main(sys.argv[1:])
