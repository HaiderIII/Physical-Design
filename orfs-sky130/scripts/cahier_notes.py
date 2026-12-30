#!/usr/bin/env python3
"""Turns the whole docs/cahier.md into docs/cahier-pdf/notes.pdf, without changing a word.

Usage: scripts/cahier_notes.py
Then checks that every word of the notebook is in the PDF. Exit 1 if one is missing.
"""

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / "docs" / "cahier.md"
DOC = PROJECT / "docs" / "cahier-pdf"
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
# Picture placed at the end of an entry: words of its title -> file, caption.
PICTURES = {
    "Deuxième run identique": ("puce-entiere.png", "La puce gcd, 80 x 80 µm."),
    "La première puce riscv32i": ("notes-riscv32i.jpg", "Une puce riscv32i : le même flow, un vrai petit processeur."),
    "La première puce ibex": ("notes-ibex.jpg", "La puce ibex t0154, un processeur plus grand."),
    "un trou de métal": ("notes-noc.jpg", "Le réseau 2x2 : quatre fois le même routeur, posé comme une macro."),
}
SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#", "%": r"\%",
           "_": r"\_", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}", "→": r"$\rightarrow$", "µ": r"\textmu{}",
           "²": r"\texttwosuperior{}", "°": r"\textdegree{}", "<": r"\textless{}", ">": r"\textgreater{}",
           "|": r"\textbar{}", '"': r"\textquotedbl{}"}


def escape(text):
    return "".join(SPECIAL.get(c, c) for c in text)


def code(text):
    """Code in fixed width; a long path may be cut after / _ . or -"""
    text = escape(text).replace("--", "-{}-")
    return r"\cmd{" + re.sub(r"(/|\\_|\.|(?<!\{\})-(?!\{))(?=\w)", r"\1\\allowbreak{}", text) + "}"


def inline(text):
    kept = []

    def keep(match):
        kept.append(code(match[1]))
        return f"\x00{len(kept) - 1}\x00"

    text = escape(re.sub(r"`([^`]+)`", keep, text))
    strike = re.escape(r"\textasciitilde{}") * 2
    text = re.sub(strike + "(.+?)" + strike, lambda m: r"{\color{gris}\sout{" + m[1] + "}}", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)
    return re.sub("\x00(\\d+)\x00", lambda m: r"\mbox{}" + kept[int(m[1])], text)


def body(lines):
    """Paragraphs, lists and code blocks. A line that starts with a bold label opens a paragraph."""
    out, block, kind = [], [], None

    def close():
        nonlocal block, kind
        if block and kind == "text":
            text = " ".join(block)
            out.append(r"\needspace{32mm}\lignes" if text == "**Avec mes mots :**" else inline(text) + r"\par")
        elif block:
            out.append(rf"\begin{{{kind}}}" + "".join("\n\\item " + inline(i) for i in block) + f"\n\\end{{{kind}}}")
        block, kind = [], None

    rows = iter(lines)
    for line in rows:
        item = re.match(r"- (.*)", line)  # no numbered list: a sentence may start with « 200. »
        if line.startswith("```"):
            close()
            shown = []
            for row in rows:
                if row.startswith("```"):
                    break
                shown.append(code(row) if row else "")
            out.append(r"{\small " + r"\\ ".join(shown) + r"\par}")
        elif not line.strip():
            close()
        elif item:
            if kind != "itemize":
                close()
                kind = "itemize"
            block.append(item[1])
        elif line.startswith("  ") and kind == "itemize":
            block[-1] += " " + line.strip()
        else:
            if kind != "text" or re.match(r"\*\*[^*]+\*\*", line):
                close()
                kind = "text"
            block.append(line.strip())
    close()
    return "\n".join(out)


def day(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def split(text, level):
    parts = re.split(rf"^{level} (.+)$", text, flags=re.M)
    return parts[0], list(zip(parts[1::2], parts[2::2]))


def document(text):
    fenced = re.sub(r"```.*?```", lambda m: m[0].replace("\n###", "\n\x01"), text, flags=re.S)
    intro, chapters = split(fenced, "##")
    intro = intro.split("\n", 1)[1].strip().split("\n")
    chapters = {t: b.replace("\x01", "###") for t, b in chapters}
    _, entries = split(chapters["Journal"], "###")
    dates = [e[0][:10] for e in entries]
    tex = [r"\documentclass[11pt]{article}", r"\input{preambule}", r"\hypersetup{pdftitle={Cahier de notes}}",
           r"\setcounter{secnumdepth}{1}\setcounter{tocdepth}{2}", r"\makeatletter",
           r"\renewcommand*{\l@section}[2]{\par\vspace{3mm}\noindent{\def\numberline##1{\makebox[7mm][l]{##1}}\textbf{#1}\hfill #2}\par}",
           r"\renewcommand*{\l@subsection}[2]{\par\noindent\hangindent=7mm\hspace*{7mm}#1\hfill\mbox{\hspace{4mm}\color{gris}#2}\par}",
           r"\makeatother", r"\begin{document}", r"\thispagestyle{empty}",
           r"\begin{tikzpicture}[remember picture,overlay]",
           r"\fill[probleme] (current page.north west) rectangle ([yshift=-108mm]current page.north east);",
           r"\node[anchor=south west,inner sep=0,align=left,text=white,font=\fontsize{46}{52}\selectfont\bfseries]",
           r"  at ([xshift=24mm,yshift=-94mm]current page.north west) {Cahier\\de notes};", r"\end{tikzpicture}",
           r"\par\vspace*{88mm}",
           rf"{{\Large Tout ce qui a été fait, dans l'ordre, du {day(min(dates))} au {day(max(dates))} : les essais, les erreurs, "
           r"leurs causes et les leçons.\par}", r"\vspace{4mm}", body(intro), r"\vspace{4mm}",
           r"\includegraphics[width=\linewidth,trim=0 30 0 90,clip]{img/portes.png}\par\vspace{2mm}",
           r"{\small\color{gris}Un morceau de la puce \cmd{gcd}.}\newpage",
           r"{\fontsize{21}{25}\selectfont\bfseries Sommaire\par}",
           r"\makeatletter{\small\setlength{\parskip}{1.2pt}\@starttoc{toc}}\makeatother\newpage", r"\section{Journal}"]
    for title, content in entries:
        date, name, author = re.fullmatch(r"(\S+) - (.+) \((.+)\)", title).groups()
        tex += [rf"\subsection{{{inline(name)}}}", rf"{{\small\color{{gris}}{day(date)}, {author}\par}}", body(content.split("\n"))]
        for words, (picture, caption) in PICTURES.items():
            if words in name:
                tex += [r"\begin{figure}[H]", rf"\includegraphics[width=.62\linewidth]{{img/{picture}}}",
                        rf"\caption{{{escape(caption)}}}", r"\end{figure}"]
    for title in ("Glossaire", "Règles", "Modèle d'entrée"):
        tex += [r"\newpage" if title == "Glossaire" else r"\vspace{8mm}", rf"\section{{{title}}}", body(chapters[title].split("\n"))]
    return "\n".join(tex + [r"\end{document}", ""])


def words(text):
    """Letters and digits only: line cuts, ligatures and typographic marks do not matter."""
    return "".join(re.findall(r"[^\W_]", unicodedata.normalize("NFKC", text)))


def missing(text, pdf):
    # A4 is 842 points high: the crop leaves out the page foot, at the bottom of each page.
    raw = subprocess.run(["pdftotext", "-raw", "-nopgbrk", "-x", "0", "-y", "0", "-W", "596", "-H", "775", str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    found = words(raw)
    # Each sentence piece is searched alone, so a page break costs at most a retry on its halves.
    lost = []
    for line in text.split("\n"):
        line = re.sub(r"^#+ (\d{4}-\d\d-\d\d - )?|\(Claude\)$|^\s*- ", "", line)
        for piece in line.split(" "):
            if words(piece) and words(piece) not in found:
                lost.append(piece)
        if words(line) and words(line) not in found:
            lost.append("ligne : " + line)
    return lost


def main():
    text = SOURCE.read_text()
    (DOC / "notes.tex").write_text(document(text))
    done = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "notes.tex"], cwd=DOC, capture_output=True, text=True)
    if done.returncode:
        print(done.stdout[-3000:], file=sys.stderr)
        return 1
    lost = missing(text, DOC / "notes.pdf")
    print("\n".join(lost))
    print(f"{len(lost)} écart(s) entre le cahier et le PDF")
    return bool(lost)


if __name__ == "__main__":
    sys.exit(main())
