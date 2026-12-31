"""Check docs/cahier-pdf/pytorch.tex: run every example with PyTorch and compare with the printed output.

Usage: .venv-torch/bin/python scripts/check_pytorch.py
Also recomputes the descent table, the points of the figure, the exercise answers and the chip counts.
Sentences still need a human reader. Exit code 1 if something differs.
"""
import contextlib
import csv
import io
import re
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "docs" / "cahier-pdf" / "pytorch.tex").read_text()
wrong = []


def check(name, ok, detail=""):
    if not ok:
        wrong.append(f"{name}: {detail}")


def run(source, names):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            exec(source, names)
        except Exception as error:  # the chapter on error messages shows them on purpose
            print(f"{type(error).__name__}: {error}")
    return out.getvalue()


def french(value, sign=False):
    return f"{value:{'+' if sign else ''}.3f}".replace(".", ",").replace("-", "−")


blocks = re.findall(r"\\begin\{code\}\n(.*?)\\end\{code\}(.*?)\\begin\{sortie\}\n(.*?)\\end\{sortie\}", TEXT, re.S)
check("blocks", len(blocks) == TEXT.count(r"\begin{code}") > 0, "a code block has no output block")
names = {}
for source, _, shown in blocks:
    got = run(source, names)
    check(source.strip(), got.split() == shown.split(), f"\n  shown {shown!r}\n  real  {got!r}")  # split: long messages are wrapped

# The descent by hand: (w - 3)^2 from w = 0 with a step of 0.25
w, points = torch.tensor(0.0, requires_grad=True), []
for turn in ("départ", 1, 2, 3):
    loss = (w - 3) ** 2
    loss.backward()
    move = -0.25 * w.grad.item()
    row = f"{turn} & {french(w.item())} & {french(loss.item())} & {french(w.grad.item())} & {french(move, True)}\\\\"
    check("descent", row in TEXT, row)
    points.append(f"({w.item():g},{loss.item():g})".replace("0.", "."))
    w = torch.tensor(w.item() + move, requires_grad=True)
check("figure", "".join(points) in TEXT, "".join(points))

# Exercises
check("exercise 1", (torch.tensor([2.0, 4.0]) * 10 + 1).tolist() == [21, 41])
check("exercise 2", ((torch.tensor([7.0, 2.0]) - torch.tensor([4.0, 2.0])) ** 2).mean() == 4.5)
w = torch.tensor(5.0, requires_grad=True)
((w - 3) ** 2).backward()
check("exercise 3", w.grad == 4)

seen, value = [], 0.0
for _ in range(3):  # a step of 1 jumps over the goal for ever
    w = torch.tensor(value, requires_grad=True)
    ((w - 3) ** 2).backward()
    value = w.item() - 1 * w.grad.item()
    seen.append(value)
check("step of 1", seen == [6, 0, 6], seen)

parts = [row["part"] for row in csv.DictReader(open(ROOT / "predictor" / "gcd.csv"))]
for number, words in ((parts.count("train"), "puces pour apprendre"), (parts.count("test"), "puces cachées"), (len(parts), r"puces \cmd{gcd}")):
    check("chips", f"{number} {words}" in TEXT, f"{number} {words}")

print("\n".join(wrong) or f"{len(blocks)} examples run, all outputs identical; table, figure, exercises and counts recomputed.")
sys.exit(bool(wrong))
