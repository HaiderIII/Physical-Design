"""Check docs/cahier-pdf/pytorch.tex: run every Python example and compare with the printed output.

Usage: .venv-torch/bin/python scripts/check_pytorch.py
Also recomputes the tables, the curves, the exercise answers, the numbers about our chips and the contrast of the colours.
A line "%exec: code" in the text prepares variables for the next example. Sentences still need a human reader.
Exit code 1 if something differs.
"""
import contextlib
import csv
import io
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
TEX = ROOT / "docs" / "cahier-pdf" / "pytorch.tex"
TURNS = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 3000)
BLOCK = re.compile(r"%exec: (?P<setup>[^\n]*)\n|\\begin\{python\}(?:\[[^\n]*\])?\n(?P<code>.*?)\\end\{python\}"
                   r"(?:\s*\\begin\{affiche\}\n(?P<shown>.*?)\\end\{affiche\})?", re.S)


def chips(part=None):
    rows = [r for r in csv.DictReader(open(ROOT / "predictor" / "gcd.csv")) if part in (None, r["part"])]
    return torch.tensor([float(r["clock_ns"]) for r in rows]), torch.tensor([float(r["slack_ns"]) for r in rows]), rows


def learn(step, turns=3000):
    """The line of lesson 1, written apart from predictor/lecon1.py on purpose. Returns the error at each turn, w and b."""
    clock, slack, _ = chips("train")
    w, b, errors = torch.tensor(0.0, requires_grad=True), torch.tensor(0.0, requires_grad=True), []
    for _ in range(turns):
        loss = ((w * clock + b - slack) ** 2).mean()
        errors.append(loss.item())
        gw, gb = torch.autograd.grad(loss, (w, b))
        w, b = (w - step * gw).detach().requires_grad_(), (b - step * gb).detach().requires_grad_()
    return errors, w.item(), b.item()


def curve(errors):
    return "".join(f"({t},{errors[t - 1]:.4f})" for t in TURNS)


def fr(value, digits=3, sign=False):
    value = Decimal(f"{value:.6f}").quantize(Decimal(10) ** -digits, ROUND_HALF_UP)  # 0.7685 gives 0,769, as on paper
    return f"{value:{'+' if sign else ''}f}".replace(".", ",").replace("-", "−")


def run(source, names):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            exec(source, names)
        except Exception as error:  # the chapter on error messages shows them on purpose
            print(f"{type(error).__name__}: {error}")
    return out.getvalue()


def light(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(one, two):
    high, low = sorted((light(one), light(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def main():
    torch.set_num_threads(1)
    with ProcessPoolExecutor(4, initializer=torch.set_num_threads, initargs=(1,)) as pool:
        jobs = {step: pool.submit(learn, step) for step in (0.001, 0.02, 0.05, 0.2)}
        return check_all({step: job.result() for step, job in jobs.items()})


def check_all(runs):
    text, wrong, count = TEX.read_text(), [], 0

    def check(name, ok, detail=""):
        if not ok:
            wrong.append(f"{name}: {detail}")

    def says(name, *pieces):
        for piece in pieces:
            check(name, piece in text, f"not in the text: {piece}")

    names = {}
    for block in BLOCK.finditer(text):
        if block["setup"] is not None:
            check("setup", run(block["setup"], names) == "", block["setup"])
            continue
        count += 1
        got, shown = run(block["code"], names), block["shown"] or ""
        check(block["code"].strip(), got.split() == shown.split(), f"\n  shown {shown!r}\n  real  {got!r}")  # split: long lines are wrapped
    check("blocks", count == text.count("\\begin{python}") > 0, "a block was not read")
    check("outputs", sum(b["shown"] is not None for b in BLOCK.finditer(text) if b["code"]) == text.count("\\begin{affiche}"), "an output has no code")

    # Chapter 5: four real chips. Chapter 3: the chip of the example.
    clock, slack, rows = chips("train")
    h, v = clock[16:20], slack[16:20]
    d = 0.5 * h - 1
    check("four chips", [r["trial"] for r in rows[16:20]] == ["t0028", "t0029", "t0030", "t0031"])
    for label, line in (("h", h), ("v", v), ("d = 0.5 * h - 1", d), ("d - v", d - v), ("(d - v) ** 2", (d - v) ** 2)):
        exact = [float(r["slack_ns"]) for r in rows[16:20]] if label == "v" else line.tolist()
        says("four chips", f"\\cmd{{{label}}} & " + " & ".join(fr(x) for x in exact) + "\\\\")
    says("four chips", f"\\textbf{{{fr(((d - v) ** 2).mean().item())}}} & & &")

    # Chapter 11: the four steps, and the curves
    burst = runs.pop(0.2)[0]
    for turn in (1, 10, 100, 1000, 3000):
        says("steps", f"{turn:,}".replace(",", " ") + " & " + " & ".join(fr(runs[s][0][turn - 1], 4) for s in runs))
    for step in runs:
        says(f"curve {step}", curve(runs[step][0]))
    check("step 0.2", 237500 < burst[9] < 238500 and burst[99] == float("inf") and burst[999] != burst[999], burst[9])

    # Chapter 12: the line, its exam, and where it is wrong
    _, w, b = runs[0.05]
    says("line", f"{fr(w)} × \\vh{{}} − {fr(-b)}", f"{{{w:.3f}*x-{-b:.3f}}}".replace("0.", "."))
    test_clock, test_slack, _ = chips("test")
    for step, place in ((0.05, r"\textbf{%s ns}"), (0.001, "%s ns en moyenne")):
        guess = runs[step][1] * test_clock + runs[step][2]
        says("exam", place % fr((guess - test_slack).abs().mean().item()))
        check("exam", ((guess >= 0) == (test_slack >= 0)).sum() == 13, "13 good verdicts")
    says("exam", f"{fr((slack.mean() - test_slack).abs().mean().item())} ns (toujours la moyenne)", "13 sur 19", "11 sur 19")
    check("exam", (test_slack >= 0).sum() == 11 and len(test_slack) == 19 and len(slack) == 75)
    every_clock, every_slack, every = chips()
    bad = ((w * every_clock + b >= 0) != (every_slack >= 0))
    check("verdicts", bad.sum() == 26 and bool(((every_clock[bad] > 2.2) & (every_clock[bad] < 2.8)).all()), bad.sum())
    worst = ((w * every_clock + b) - every_slack).abs().argmax()
    check("largest error", every[worst]["trial"] == "t0029" and fr(w * 0.919 + b, 2) == "−1,04" and fr(every_slack[worst].item(), 2) == "−1,50")
    same = every_slack[every_clock == 2.5]
    check("2.5 ns", len(same) == 22 and fr(same.min().item()) == "−0,064" and fr(same.max().item(), 3, True) == "+0,041", same)

    # Exercises and the challenge
    check("exercise 2", (torch.tensor([2.0, 4.0]) * 10 + 1).tolist() == [21, 41])
    check("exercise 3", ((torch.tensor([7.0, 2.0]) - torch.tensor([4.0, 2.0])) ** 2).mean() == 4.5)
    check("exercise 4", 1.5 * 6 + 4 == 13)
    check("exercise 5", abs(2 - 0.1 * 4 - 1.6) < 1e-9)
    program = next(b["code"] for b in BLOCK.finditer(text) if b["code"] and "pas = 0.01" in b["code"])
    check("challenge", (got := run(program.replace("pas = 0.01", "pas = 0.05"), {})) == "nan nan\n", got)

    # Colours: every text colour on every background of a box
    colours = dict(re.findall(r"\\definecolor\{(\w+)\}\{HTML\}\{(\w+)\}", (TEX.parent / "preambule.tex").read_text() + text))
    for ink in ("encre", "gris", "cw", "cb", "horloge", "donneefond", "probleme", "maths"):
        for ground, value in [("white", "FFFFFF")] + [c for c in colours.items() if c[0].startswith("fond")]:
            check("contrast", contrast(colours[ink], value) >= 7, f"{ink} on {ground}: {contrast(colours[ink], value):.1f}")
    check("contrast", contrast(colours["encre"], colours["titreretenir"]) >= 7, "title of the yellow box")

    print("\n".join(wrong) or f"{count} examples run, all outputs identical; tables, curves, exam, exercises and contrast recomputed.")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
