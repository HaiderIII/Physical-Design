#!/usr/bin/env python3
"""Check the PDF notebook against the run reports, the PDK and basic formulas.

Usage: scripts/check_cahier.py               check docs/cahier-pdf/cahier.pdf
       scripts/check_cahier.py --self-test   also prove that a wrong digit is caught
       scripts/check_cahier.py --pdf FILE    check another PDF

1. Formulas: slack, fmax, utilization, power, transistor size, recomputed.
2. PDK: layers and inverter shapes used by the figures, compared with LEF and GDS.
3. Numbers: every number with a unit in the PDF must match a source. A number that
   no rule covers is an error, so new text cannot slip through.
4. Readability: contrast, colour-blind separation and font size.

It does not import scripts/cahier_mesures.py on purpose: a shared parser would hide a
shared mistake. Exit codes: 0 all good, 1 error found, 2 a source is missing.
Sentences without numbers still need a human reader: they are listed at the end.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
RUNS = PROJECT / "runs"
DOC = PROJECT / "docs" / "cahier-pdf"
DESIGN = "sky130hd/gcd"
P = "/OpenROAD-flow-scripts/flow/platforms/sky130hd"

results = []  # (section, ok, text)


def check(section, text, ok, detail=""):
    results.append((section, bool(ok), text + (f" : {detail}" if detail else "")))


def close(section, text, got, expected, tolerance):
    check(section, text, abs(got - expected) <= tolerance, f"{got:.4g} et {expected:.4g}, tolérance {tolerance:g}")


# ---------------------------------------------------------------- sources
def floats(line):
    return [float(x) for x in re.findall(r"-?\d+\.\d+", line)]


class Run:
    """One run, read from the text reports, the DEF, the netlist and the SDC."""

    def __init__(self, variant, root=RUNS):
        self.reports, self.results, self.logs = (root / k / DESIGN / variant for k in ("reports", "results", "logs"))
        self.rpt = (self.reports / "6_finish.rpt").read_text()
        self.sdc = (self.results / "6_final.sdc").read_text()
        self.deftext = (self.results / "6_final.def").read_text()
        self.netlist = (self.results / "6_final.v").read_text()
        self.period = float(re.search(r"create_clock -name core_clock -period ([\d.]+)", self.sdc)[1])
        self.input_delay = float(re.search(r"set_input_delay ([\d.]+)", self.sdc)[1])
        self.output_delay = float(re.search(r"set_output_delay ([\d.]+)", self.sdc)[1])
        self.wns = self.value("critical path slack")
        self.arrival = self.value("critical path delay")
        self.tns = float(re.search(r"^tns max (-?[\d.]+)", self.rpt, re.M)[1])
        self.period_min, self.fmax = map(float, re.search(r"core_clock period_min = ([\d.]+) fmax = ([\d.]+)", self.rpt).groups())
        self.setup_count = int(re.search(r"setup violation count (\d+)", self.rpt)[1])
        self.hold_count = int(re.search(r"hold violation count (\d+)", self.rpt)[1])
        self.setup = self.path("path_delay max reg to reg")
        self.hold = self.path("report_checks -path_delay min")
        rows = re.findall(r"^(Sequential|Combinational|Clock|Macro|Pad|Total)" + r"\s+(\d\.\d+e\S+)" * 4, self.rpt, re.M)
        self.power = {name: [float(x) for x in rest] for name, *rest in rows}
        self.kl_drc = int((self.reports / "6_drc_count.rpt").read_text())
        comps = re.search(r"^COMPONENTS.*?^END COMPONENTS", self.deftext, re.S | re.M)[0]
        self.cells = re.findall(r"^\s*- \S+ sky130_fd_sc_hd__(\w+)", comps, re.M)
        self.logic = [c for c in self.cells if not c.startswith("fill")]
        self.rows = len(re.findall(r"^ROW ", self.deftext, re.M))
        units = int(re.search(r"^UNITS DISTANCE MICRONS (\d+)", self.deftext, re.M)[1])
        box = [int(x) / units for x in re.findall(r"-?\d+", re.search(r"^DIEAREA .*", self.deftext, re.M)[0])]
        self.die = (box[2] - box[0], box[3] - box[1])
        self.registers = [c for c in self.cells if re.match(r"(e?dfxtp|dfrtp|dfstp)", c)]
        self.routing = self.router()
        self.steps = {}
        for log in self.logs.glob("*.log"):
            for clock in re.findall(r"Elapsed time: ([\d:.]+)\[h:\]", log.read_text(errors="replace")):
                total = 0.0
                for part in clock.split(":"):
                    total = total * 60 + float(part)
                key = "drc" if log.name.startswith("6_drc") else log.name[0]
                self.steps[key] = self.steps.get(key, 0) + total
        self.json = {}
        for path in sorted(self.logs.glob("*.json")):
            self.json.update(json.loads(path.read_text()))

    def value(self, title):
        return float(re.search(rf"^finish {title}\n-+\n(-?[\d.]+)", self.rpt, re.M)[1])

    def path(self, title):
        start = self.rpt.index(title)
        block = self.rpt[start:self.rpt.index("slack (", start) + 20]
        launch, capture = block.split("data arrival time", 1)
        line = lambda text, label: next((floats(x) for x in text.splitlines() if label in x), None)
        cells = [(floats(x), x) for x in launch.splitlines() if re.search(r"/(X|Y|Q) \(sky130", x)]
        q = next((i for i, (_, x) in enumerate(cells) if "/Q (" in x), None)
        start_point = re.search(r"Startpoint: (\S+)", block)[1]
        end_point = re.search(r"Endpoint: (\S+)", block)[1]
        library = line(capture, "library setup time") or line(capture, "library hold time")
        return {"start": start_point, "end": end_point, "capture": line(capture, "clock reconvergence")[1],
                "launch": (line(launch, "/CLK ") or [0, 0])[1], "library": library[0],
                "root": line(block, "clkbuf_0_clk/X")[-2 if "Fanout" in block else 1],
                "required": line(capture, "data required time")[0], "arrival": floats(launch.splitlines()[-1])[-1],
                "q": cells[q][0][-1] if q is not None else None, "gates": len(cells) - q - 1 if q is not None else None,
                "slack": float(re.search(r"(-?[\d.]+)\s+slack \(", block)[1])}

    def router(self):
        """Violations left after each pass, from the detailed router log."""
        text = (self.logs / "5_2_route.log").read_text()
        return [int(x) for x in re.findall(r"Completing 100% with (\d+) violations\.(?:(?!Completing).)*?\n\[INFO DRT-0199\]\s+Number of violations = \d+", text, re.S)], \
               [int(x) for x in re.findall(r"\[INFO DRT-0199\]\s+Number of violations = (\d+)", text)]


PDK_SCRIPT = r'''
import json
import klayout.db as db
P = "%s/"
lay = db.Layout()
lay.read(P + "gds/sky130_fd_sc_hd.gds")
cell = lay.cell("sky130_fd_sc_hd__inv_1")
def region(layer, datatype):
    return db.Region(cell.begin_shapes_rec(lay.layer(layer, datatype))).merged()
def boxes(r):
    return sorted([p.bbox().left*lay.dbu, p.bbox().bottom*lay.dbu, p.bbox().right*lay.dbu, p.bbox().top*lay.dbu] for p in r.each())
gate = region(66, 20) & region(65, 20)
nwell = region(64, 20)
layers = {"nwell": (64,20), "diff": (65,20), "poly": (66,20), "licon": (66,44), "li1": (67,20), "mcon": (67,44), "met1": (68,20)}
print(json.dumps({
    "tlef": open(P + "lef/sky130_fd_sc_hd.tlef").read(),
    "lef": open(P + "lef/sky130_fd_sc_hd_merged.lef").read().split("MACRO sky130_fd_sc_hd__inv_1\n")[1].split("END sky130_fd_sc_hd__inv_1\n")[0],
    "gates": boxes(gate), "pmos": boxes(gate & nwell),
    "areas": {n: region(*k).area() * lay.dbu**2 for n, k in layers.items()},
    "boxes": {n: boxes(region(*k)) for n, k in layers.items()}}))
''' % P


def read_pdk():
    digest = re.search(r"sha256:[0-9a-f]{64}", (PROJECT / "scripts" / "run_orfs.sh").read_text())[0]
    out = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", "python3",
                          f"openroad/orfs@{digest}", "-"], input=PDK_SCRIPT, capture_output=True, text=True, check=True, timeout=120)
    return json.loads(out.stdout)


# ---------------------------------------------------------------- 1. formulas
def check_formulas(runs):
    s = "Formules"
    for name, r in runs.items():
        u, h = r.setup, r.hold
        # Reports print 2 decimals: a sum of n printed terms is known within n * 0.005.
        close(s, f"{name} setup, limite = période + horloge − setup", r.period + (u["capture"] - r.period) + u["library"], u["required"], .011)
        close(s, f"{name} setup, slack = limite − arrivée", u["required"] - u["arrival"], u["slack"], .011)
        close(s, f"{name} setup, slack du rapport = slack précis", u["slack"], r.wns, .0051)
        close(s, f"{name} hold, limite = horloge + temps de hold", h["capture"] + h["library"], h["required"], .011)
        close(s, f"{name} hold, slack = arrivée − limite", h["arrival"] - h["required"], h["slack"], .011)
        close(s, f"{name} période minimale = période − slack", r.period - r.wns, r.period_min, .0051)
        close(s, f"{name} fmax = 1 / période minimale (MHz)", 1e3 / (r.period - r.wns), r.fmax, .02)
        check(s, f"{name} TNS entre WNS et nombre × WNS", r.setup_count * min(r.wns, 0) - .01 <= r.tns <= min(r.wns, 0) + .01, f"{r.tns}")
        check(s, f"{name} setup violé si et seulement si slack < 0", (r.setup_count > 0) == (r.wns < 0))
        total = r.power["Total"]
        close(s, f"{name} puissance totale = somme des groupes (mW)", 1e3 * sum(v[3] for k, v in r.power.items() if k != "Total"), 1e3 * total[3], .02)
        close(s, f"{name} puissance = interne + commutation + fuite (mW)", 1e3 * sum(total[:3]), 1e3 * total[3], .02)
        check(s, f"{name} fuite négligeable (moins de 0,1 %)", total[2] < 1e-3 * total[3])
        close(s, f"{name} délai d'entrée = 20 % de la période", r.input_delay, .2 * r.period, 1e-6)
        close(s, f"{name} délai de sortie = 20 % de la période", r.output_delay, .2 * r.period, 1e-6)
        area, core = (r.json[f"finish__design__{k}"] for k in ("instance__area__stdcell", "core__area"))
        close(s, f"{name} utilisation = surface des portes / cœur", area / core, r.json["finish__design__instance__utilization__stdcell"], 1e-5)
        close(s, f"{name} surface de la puce = largeur × hauteur (µm²)", r.die[0] * r.die[1], r.json["finish__design__die__area"], 1)
        check(s, f"{name} cellules du DEF hors remplissage = compte d'OpenROAD", len(r.logic) == r.json["finish__design__instance__count__stdcell"], len(r.logic))
        done, final = r.routing
        check(s, f"{name} routeur : log et JSON donnent les mêmes violations",
              final == [r.json[f"detailedroute__route__drc_errors__iter:{i}"] for i in range(len(final))], final)
        check(s, f"{name} branches d'horloge : 4, et tous les registres reliés",
              sorted(tree(r)) == sorted(set(tree(r))) and len(tree(r)) == 4 and sum(tree(r).values()) == len(r.registers), tree(r))
    a, b = runs["base"], runs["clk2p5"]
    share = math.log(b.period / a.period) / math.log(a.power["Total"][3] / b.power["Total"][3])
    check(s, "l'horloge explique plus de la moitié de la baisse de puissance (P proportionnelle à f)", share > .5, f"{share:.0%}")
    check(s, "base : hold depuis l'entrée reset, clk2p5 : hold entre registres", a.hold["start"] == "reset" and b.hold["start"] != "reset")
    check(s, "temps de hold négatif : la limite est avant le top", all(r.hold["library"] < 0 for r in runs.values()))
    twin = RUNS / "repeat2" / "runs" / "results" / DESIGN / "base"
    if twin.is_dir():
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        same = {f: sha(a.results / f) == sha(twin / f) for f in ("6_final.v", "6_final.def", "3_place.odb", "5_route.odb", "6_final.gds", "6_final.spef")}
        check(s, "deux runs : netlist, placement, routage identiques ; GDS et SPEF différents",
              list(same.values()) == [True] * 4 + [False] * 2, same)
    else:
        check(s, "deux runs identiques : dossier runs/repeat2 absent", False)


def tree(run):
    leaves = re.findall(r"\.CLK\s*\(\s*(clknet_\w+?__leaf_clk)\s*\)", run.netlist)
    return {k: leaves.count(k) for k in sorted(set(leaves))}


# ---------------------------------------------------------------- 2. PDK and figure data
def measures():
    text = (DOC / "mesures.tex").read_text()
    return {k: v for k, v in re.findall(r"\\mesure\{([^}]+)\}\{([^}]*)\}", text)}


def check_pdk(pdk, runs):
    s = "PDK"
    m = measures()
    expected_dir = {"li1": "VERTICAL", "met1": "HORIZONTAL", "met2": "VERTICAL", "met3": "HORIZONTAL", "met4": "VERTICAL", "met5": "HORIZONTAL"}
    thick = {}
    for layer, direction in expected_dir.items():
        body = pdk["tlef"].split(f"\nLAYER {layer}\n")[1].split(f"\nEND {layer}")[0]
        check(s, f"{layer} : sens du schéma", f"DIRECTION {direction}" in body)
        thick[layer] = float(re.search(r"^\s+THICKNESS\s+([\d.]+)", body, re.M)[1])
        close(s, f"{layer} : épaisseur du schéma (µm)", float(m[f"couche/{layer}"]), thick[layer], 1e-9)
    check(s, "couches de plus en plus épaisses vers le haut", list(thick.values()) == sorted(thick.values()))
    # Shapes: compare area and bounding boxes of what is drawn with the GDS.
    drawn = dict(re.findall(r"forme@(\w+)\\endcsname\{(.*?)\}", (DOC / "inverseur-formes.tex").read_text(), re.S))
    for name, area in pdk["areas"].items():
        polygons = [[tuple(map(float, p)) for p in re.findall(r"\((-?[\d.]+),(-?[\d.]+)\)", part)] for part in drawn[name].split("cycle") if "(" in part]
        shoelace = sum(abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]))) / 2 for p in polygons)
        boxes = sorted([min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)] for p in polygons)
        same = len(boxes) == len(pdk["boxes"][name]) and all(abs(a - b) < 1e-3 for u, v in zip(boxes, pdk["boxes"][name]) for a, b in zip(u, v))
        check(s, f"inverseur, {name} : mêmes formes que le GDS", same and abs(shoelace - area) < 1e-4, f"{len(boxes)} formes")
    # LEF view drawn by hand in schemas/inverseur.tex: each rectangle of the pins must be there.
    source = (DOC / "schemas" / "inverseur.tex").read_text()
    rects = {tuple(map(float, r)) for r in re.findall(r"\((-?[\d.]+),(-?[\d.]+)\) rectangle \((-?[\d.]+),(-?[\d.]+)\)", source)}
    for pin in ("A", "Y", "VGND", "VPWR"):
        body = pdk["lef"].split(f"PIN {pin}\n")[1].split(f"END {pin}")[0]
        want = {tuple(map(float, r)) for r in re.findall(r"RECT\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)", body)}
        check(s, f"broche {pin} : mêmes rectangles que le LEF", want <= rects, sorted(want - rects) or f"{len(want)}")
    size = tuple(map(float, re.search(r"SIZE\s+([\d.]+) BY\s+([\d.]+)", pdk["lef"]).groups()))
    check(s, "contour de la porte dans le schéma", (0.0, 0.0, *size) in rects, size)
    gates = [(x2 - x1, y2 - y1) for x1, y1, x2, y2 in pdk["gates"]]
    check(s, "deux transistors, dont un seul dans le caisson N", len(gates) == 2 and len(pdk["pmos"]) == 1)
    close(s, "surface de grille = somme L × W, comme dans le LEF (µm²)", sum(l * w for l, w in gates),
          float(re.search(r"ANTENNAGATEAREA\s+([\d.]+)", pdk["lef"])[1]), 1e-6)
    check(s, "un seul inv_1 dans la puce à 1,1 ns", runs["base"].cells.count("inv_1") == 1)
    # Figure data against the reports, parsed here a second time.
    for letter, r in (("A", runs["base"]), ("B", runs["clk2p5"])):
        want = {"T": r.period, "setup/lat": r.setup["launch"], "setup/q": r.setup["q"], "setup/portes": r.setup["gates"],
                "setup/arrivee": r.setup["arrival"], "setup/top": r.setup["capture"], "setup/tsetup": -r.setup["library"],
                "setup/limite": r.setup["required"], "hold/arrivee": r.hold["arrival"], "hold/top": r.hold["capture"],
                "hold/thold": r.hold["library"], "hold/limite": r.hold["required"], "arbre/tete": r.setup["root"], "setup/slack": r.wns, "setup/ecart": abs(r.wns),
                "hold/slack": r.hold["slack"], "util/final": 100 * r.json["finish__design__instance__utilization__stdcell"],
                "util/synthese": 100 * r.json["synth__design__instance__area__stdcell"] / r.json["finish__design__core__area"]}
        want |= {f"duree/{k}": r.steps[s] for k, s in zip(("synth", "floor", "place", "cts", "route", "fin", "drc"), ("1", "2", "3", "4", "5", "6", "drc"))}
        want |= {f"arbre/{i}": n for i, n in enumerate(tree(r).values())} | {f"routeur/{i}": n for i, n in enumerate(r.routing[1])}
        # Text reports print fewer digits than the figures keep.
        slop = {"setup/slack": 1e-4, "setup/ecart": 1e-4, "hold/slack": .0051, "util/final": .001, "util/synthese": .001}
        bad = {k: (m[f"{letter}/{k}"], v) for k, v in want.items() if abs(float(m[f"{letter}/{k}"]) - v) > slop.get(k, 1e-5)}
        check(s, f"données des schémas, horloge {r.period} ns", not bad, bad or f"{len(want)} valeurs")
        forgotten = {k[2:] for k in m if k.startswith(letter + "/")} - set(want) - {"aires", "slacks"}
        check(s, f"aucune donnée de schéma oubliée, horloge {r.period} ns", not forgotten, forgotten or "")
        stages = {"aires": ("synth", "floorplan", "detailedplace", "cts", "globalroute"), "slacks": ("floorplan", "detailedplace", "cts", "globalroute", "finish")}
        for key, names in stages.items():
            metric = "design__instance__area__stdcell" if key == "aires" else "timing__setup__ws"
            points = [float(y) for y in re.findall(r",(-?[\d.]+)\)", m[f"{letter}/{key}"])]
            true = [r.json[f"{n}__{metric}"] for n in names]
            check(s, f"courbe « {key} », horloge {r.period} ns", all(abs(a - b) <= (.5 if key == "aires" else .0005) + 1e-9 for a, b in zip(points, true)) and len(points) == 5)


# ---------------------------------------------------------------- 3. numbers in the PDF
UNIT = r"(?:ns|µm²|µm2|µm|mW|mV|V|MHz|%|s|Mio|Gio)"
NUMBER = r"[−+]?\d+(?:,\d+)?"


def to_float(text):
    return float(text.replace("−", "-").replace(",", "."))


def rounds_to(text, value):
    """True when `text` is `value` rounded to the digits that are printed."""
    digits = len(text.split(",")[1]) if "," in text else 0
    return abs(to_float(text) - value) <= .5 * 10 ** -digits + 1e-9


def pdf_text(path):
    raw = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout
    return re.sub(r"\s+", " ", raw)


def claims(runs, pdk):
    """(pattern, expected values, what). Each group of the pattern is one number."""
    a, b = runs["base"], runs["clk2p5"]
    mw = lambda r: 1e3 * r.power["Total"][3]
    area = lambda r: r.json["finish__design__instance__area__stdcell"]
    util = lambda r: 100 * r.json["finish__design__instance__utilization__stdcell"]
    synth_util = 100 * a.json["synth__design__instance__area__stdcell"] / a.json["finish__design__core__area"]
    volts = lambda r: 1e3 * float(re.findall(r"Worstcase IR drop:\s+(\S+)", (r.logs / "6_report.log").read_text())[1])
    size = tuple(map(float, re.search(r"SIZE\s+([\d.]+) BY\s+([\d.]+)", pdk["lef"]).groups()))
    thick = [float(re.search(r"^\s+THICKNESS\s+([\d.]+)", pdk["tlef"].split(f"\nLAYER {n}\n")[1], re.M)[1]) for n in ("met5", "met4", "met3", "met2", "met1", "li1")]
    log = (RUNS / "gcd_run.log").read_text()
    buffers = lambda r: r.json["finish__design__instance__count__class:timing_repair_buffer"]
    n = NUMBER
    rules = [
        (rf"puce de ({n}) × ({n}) µm", [a.die[0], a.die[1]], "taille de la puce"),
        (rf"puce entière, ({n}) × ({n}) µm : ({n}) rangées et ({n}) cellules", [a.die[0], a.die[1], a.rows, len(a.logic)], "puce entière"),
        (rf"besoin d’environ ({n}) ns", [a.period_min], "période minimale"),
        (rf"mesure ({n}) × ({n}) µm", list(size), "taille de l'inverseur"),
        (rf"({n}) registres\. Tous reçoivent le top vers ({n}) ns", [len(a.registers), a.setup["launch"]], "arbre d'horloge"),
        (rf"atteint les ({n}) registres", [len(a.registers)], "registres"),
        (rf"est à ({n}) mV", [volts(a)], "pire hausse de la masse"),
        (rf"atteindre le registre \(({n}) ns\)", [a.setup["capture"] - a.period], "latence d'horloge"),
        (rf"le setup \(({n}) ns\)", [-a.setup["library"]], "temps de setup"),
        (rf"donne ({n}) \+ ({n}) − ({n}), soit environ ({n}) ns", [a.period, a.setup["capture"] - a.period, -a.setup["library"], a.setup["required"]], "limite de setup"),
        (rf"donnée arrive à ({n}) ns : elle a ({n}) ns de retard", [a.setup["arrival"], -a.wns], "retard"),
        (rf"slack valait déjà ({n}) ns au floorplan", [a.json["floorplan__timing__setup__ws"]], "slack au floorplan"),
        (rf"hold de ce registre est négatif, ({n}) ns, donc la limite est à ({n}) − ({n}) = ({n}) ns", [a.hold["library"], a.hold["capture"], -a.hold["library"], a.hold["required"]], "limite de hold"),
        (rf"retard : ({n}) ns", [-a.wns], "schéma setup, retard"),
        (rf"marge : (0,\d+) ns", [b.wns], "schéma setup, marge"),
        (rf"marge : (\+{n}) ns", [a.hold["slack"]], "schéma hold, marge"),
        (rf"({n}) portes à la suite", [a.setup["gates"]], "portes du chemin critique"),
        (rf"ils valent ({n}) %", [100 * a.input_delay / a.period], "délais d'entrée"),
        (rf"délai vaut ici ({n}) %", [100 * a.input_delay / a.period], "délai d'entrée"),
        (rf"d’entrée vaut ({n}) % de la période : il passe de ({n}) à ({n}) ns", [100 * a.input_delay / a.period, a.input_delay, b.input_delay], "délai d'entrée de reset"),
        (rf"mis ({n}) buffers de réparation, contre ({n}) à", [buffers(a), buffers(b)], "buffers"),
        (rf"surface baisse de ({n}) %", [100 * (1 - area(b) / area(a))], "baisse de surface"),
        (rf"moins rempli : ({n}) % au lieu de ({n}) %", [util(b), util(a)], "remplissage"),
        (rf"puissance est divisée par ({n})", [mw(a) / mw(b)], "baisse de puissance"),
        (rf"horloge, ({n}) fois plus lente", [b.period / a.period], "rapport des périodes"),
        (rf"un peu, de ({n}) à ({n}) MHz", [a.fmax, b.fmax], "fmax"),
        (rf"marge est très mince : ({n}) ns", [b.wns], "marge à 2,5 ns"),
        (rf"on demande ({n}) % et on obtient ({n}) %", [core_target(), util(a)], "cible et résultat"),
        (rf"cible de ({n}) %", [core_target()], "cible d'utilisation"),
        (rf"({n}) % ({n}) % ({n}) %", [synth_util, util(b), util(a)], "schéma du remplissage"),
        (rf"non, ({n}) ns", [a.wns], "contrôles"), (rf"oui, ({n}) ns", [b.wns], "contrôles"),
        (rf"({n}) s de flow, ({n}) s de DRC", [int(re.search(r"flow_seconds=(\d+)", log)[1]), a.steps["drc"]], "durées du premier run"),
        (rf"passe-t-il de ({n}) à ({n}) ns", [a.hold["slack"], b.hold["slack"]], "hold des deux runs"),
        (rf"entre registres, avec ({n}) ns", [b.hold["slack"]], "hold à 2,5 ns"),
        (rf"({n}) ns ({n}) ({n}) µm. ({n}) mW ({n}) ({n}) ns ({n}) ({n}) µm. ({n}) mW ({n})",
         [a.wns, a.setup_count, area(a), mw(a), a.kl_drc, b.wns, b.setup_count, area(b), mw(b), b.kl_drc], "tableau de la page 2"),
        (rf"({n}) ns ({n}) ns ({n}) ({n}) ns ({n}) MHz", [a.wns, a.tns, a.setup_count, a.period_min, a.fmax], "tableau du rapport de timing"),
        (rf"finit à ({n}) violations\. ({n}) :", None, "erreur rayée : 117 affiché pendant le passage, 122 à la fin"),
        (rf"entrée clk ({n}) ({n}) " + " ".join([rf"({n}) registres"] * 4), [a.setup["root"], a.setup["launch"], *tree(a).values()], "schéma de l'arbre d'horloge"),
        (rf"tout seul ({n}) ({n}) ({n}) ({n}) passage 1", a.routing[1], "schéma du routeur"),
        (rf"\(DRC\) \? ({n}) erreur ({n}) erreur", [a.kl_drc, b.kl_drc], "schéma des contrôles"),
        (rf"Avec ({n}) retards", [a.setup_count], "nombre de retards"),
        (rf"horloge, de ({n}) à ({n}) ns", [a.period, b.period], "périodes comparées"),
        (rf"entre ({n}) et ({n}) ns", [a.period, b.period], "périodes comparées"),
        (r"face à (1,8) V", [1.8], "tension nominale du PDK (tt_025C_1v80)"),
    ]
    for label, value in zip(("1. Synthèse", "2. Floorplan", "3. Placement", "4. Horloge", "5. Routage", "6. Finition", "Contrôles"),
                            (a.steps[k] for k in ("1", "2", "3", "4", "5", "6", "drc"))):
        rules.append((rf"({n}) ?s {re.escape(label)}", [value], f"durée, {label}"))
    for label, value in (("limite", a.setup["required"]), ("limite", b.setup["required"]), ("limite", a.hold["required"]), ("top suivant", a.setup["capture"]),
                         ("top suivant", b.setup["capture"]), ("arrivée", a.setup["arrival"]), ("arrivée", b.setup["arrival"]),
                         ("top au registre", a.hold["capture"]), ("donnée arrive", a.hold["arrival"])):
        rules.append((rf"{label} : ({value:.2f})".replace(".", ","), [value], f"schéma, {label} {value:.2f}"))
    for value in thick:
        rules.append((rf"({value:.2f}) µm".replace(".", ","), [value], f"épaisseur {value} µm"))
    for r in (a, b):
        rules.append((rf"(?<![\d,+−-])({r.period:.1f}) ns".replace(".", ","), [r.period], f"période {r.period} ns"))
    return rules


def bars(runs):
    """The ten areas printed on the bar chart, whatever their order in the PDF text."""
    return sorted(round(r.json[f"{s}__design__instance__area__stdcell"]) for r in runs.values()
                  for s in ("synth", "floorplan", "detailedplace", "cts", "globalroute"))


def core_target():
    """CORE_UTILIZATION published for gcd, read from the first run log or the design config."""
    digest = re.search(r"sha256:[0-9a-f]{64}", (PROJECT / "scripts" / "run_orfs.sh").read_text())[0]
    if not hasattr(core_target, "value"):
        out = subprocess.run(["docker", "run", "--rm", "--network", "none", "--entrypoint", "cat", f"openroad/orfs@{digest}",
                              "/OpenROAD-flow-scripts/flow/designs/sky130hd/gcd/config.mk"], capture_output=True, text=True, check=True, timeout=60)
        core_target.value = float(re.search(r"CORE_UTILIZATION\s*=\s*(\d+)", out.stdout)[1])
    return core_target.value


# Numbers that no run or PDK file can prove, with the reason.
DECLARED = [(r"restait que 25 Gio", "espace libre du Mac, noté le 24/12"),
            (r"478 Mio de mémoire", "mémoire du conteneur, mesurée pendant le run, notée dans docs/setup.md"),
            (r"carré de 6 µm", "cadre choisi pour la capture KLayout")]

# Not measurements: axis marks, dates, file names, image digest.
NOT_DATA = (r"registre 0,5 1 1,5 2 marge", r"registre 0,5 temps \(ns\) 2,5 1 1,5 2 2,5 temps", r"0,2 0,4 0,6 0,8 temps", r"−0,5 horloge", r"−1,0 −1,5 Floorplan",
            r"\d \d00", r"\d\d/12/2026", r"décembre 2026", r"sky\d+\w*")


def check_numbers(text, rules, areas):
    """Return the problems, and the position of each number that was compared."""
    problems, checked = [], []
    for pattern, values, what in rules:
        found = list(re.finditer(pattern, text))
        if not found:
            problems.append(f"{what} : texte introuvable dans le PDF ({pattern})")
        for m in found:
            for i, value in enumerate(values or [], 1):
                checked.append((m.span(i), pattern))
                if not rounds_to(m[i], value):
                    problems.append(f"{what} : le PDF dit {m[i]}, la source donne {value:.4g}")
    spans = [span for span, _ in checked] + [m.span() for pattern in [p for p, _ in DECLARED] + list(NOT_DATA) + [r"finit à 117.*?122 : le log affiche 117"]
                                             for m in re.finditer(pattern, text)]
    chart = re.search(r"Surface des portes \(.*?Synthèse", text)
    printed = [(m.span(), int(m[0])) for m in re.finditer(r"(?<!\d)\d{4}(?!\d)", text[:chart.end()]) if m.start() > chart.start()] if chart else []
    spans += [span for span, _ in printed]
    checked += [(span, "bars") for span, _ in printed]
    if sorted(v for _, v in printed) != areas:
        problems.append(f"graphique de surface : {sorted(v for _, v in printed)}, les runs donnent {areas}")
    # Every number with a unit, with a decimal part or with three digits must have been read.
    for m in re.finditer(rf"(?<![\w,/.])({NUMBER})(?: ?{UNIT}(?![\wà-ÿ]))?", text):
        needs_proof = m[0] != m[1] or "," in m[1] or len(m[1]) >= 3
        if needs_proof and not any(s <= m.end(1) - 1 < e for s, e in spans):
            problems.append(f"nombre non contrôlé : « {text[max(0, m.start() - 30):m.end() + 10]} »")
    return problems, checked


def self_test(text, rules, areas):
    """Change the last digit of each checked number: every change must be reported."""
    _, checked = check_numbers(text, rules, areas)
    missed = []
    for (start, end), pattern in sorted(set(checked)):
        digit = text[end - 1]
        for other in (str((int(digit) + 1) % 10), str((int(digit) + 9) % 10)):
            if not check_numbers(text[:end - 1] + other + text[end:], rules, areas)[0]:
                missed.append(f"{text[max(0, start - 25):end + 6]} → {other}")
    return len({span for span, _ in checked}), missed


# ---------------------------------------------------------------- 4. readability
def linear(color):
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in color]


def contrast(a, b):
    lum = sorted((sum(w * c for w, c in zip((.2126, .7152, .0722), linear(x))) for x in (a, b)), reverse=True)
    return (lum[0] + .05) / (lum[1] + .05)


def mix(color, percent):
    return [c * percent / 100 + 1 - percent / 100 for c in color]


CVD = {"protan": ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
       "deutan": ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881))}


def oklab(rgb):
    r, g, b = rgb
    l, m, s = (max(v, 0) ** (1 / 3) for v in (.4122214708 * r + .5363325363 * g + .0514459929 * b,
                                              .2119034982 * r + .6806995451 * g + .1073969566 * b, .0883024619 * r + .2817188376 * g + .6299787005 * b))
    return (.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s)


def separation(a, b, matrix=None):
    points = []
    for color in (a, b):
        rgb = linear(color)
        if matrix:
            rgb = [min(1, max(0, sum(k * c for k, c in zip(row, rgb)))) for row in matrix]
        points.append(oklab(rgb))
    return 100 * math.dist(*points)


def check_readability(pdf):
    s = "Lisibilité"
    source = (DOC / "preambule.tex").read_text()
    c = {n: [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] for n, h in re.findall(r"\\definecolor\{(\w+)\}\{HTML\}\{(\w{6})\}", source)}
    c["blanc"] = [1, 1, 1]
    c["vert"] = [0, 130 / 255, 51 / 255]
    for text, back in (("encre", "blanc"), ("encre", "clair"), ("gris", "blanc"), ("gris", "clair"), ("probleme", "blanc"), ("donneefond", "blanc"),
                       ("horloge", "blanc"), ("blanc", "horloge"), ("blanc", "donneefond")):
        value = contrast(c[text], c[back])
        check(s, f"texte {text} sur {back} : contraste d'au moins 7", value >= 7, f"{value:.1f}")
    for name, percent in (("donnee", 22), ("horloge", 14), ("problemefond", 14)):
        value = contrast(c["encre"], mix(c[name], percent))
        check(s, f"texte encre sur {name} pâle : contraste d'au moins 7", value >= 7, f"{value:.1f}")
    for shape, back in (("problemefond", "blanc"), ("donnee", "blanc"), ("horloge", "blanc"), ("trait", "blanc"), ("problemefond", "encre")):
        value = contrast(c[shape], c[back])
        check(s, f"surface {shape} à côté de {back} : contraste d'au moins 3", value >= 3, f"{value:.1f}")
    value = contrast(c["problemefond"], mix(c["vert"], 38))
    check(s, "grille rouge sur diffusion verte : contraste d'au moins 2", value >= 2, f"{value:.1f}")
    value = contrast(c["blanc"], c["problemefond"])
    check(s, "grand titre blanc sur rouge : contraste d'au moins 4,5", value >= 4.5, f"{value:.1f}")
    lines = ("problemefond", "donnee", "horloge", "encre")
    for i, one in enumerate(lines):
        for two in lines[i + 1:]:
            worst = min(separation(c[one], c[two], m) for m in CVD.values())
            check(s, f"{one} et {two} distincts pour une personne daltonienne", worst >= 8 and separation(c[one], c[two]) >= 15, f"écart {worst:.0f}")
    xml = subprocess.run(["mutool", "draw", "-q", "-F", "stext", "-o", "-", str(pdf)], capture_output=True, text=True).stdout
    sizes = {}
    for size, chunk in re.findall(r'<font name="[^"]*" size="([\d.]+)">(.*?)</font>', xml, re.S):
        letters = "".join(re.findall(r' c="([^"]*)"', chunk)).strip()
        if letters:
            sizes.setdefault(round(float(size), 1), set()).add(letters[:20])
    check(s, "aucun texte sous 8 points", sizes and min(sizes) >= 8, f"plus petit : {min(sizes)} pt" if sizes else "mutool absent")


HUMAN = ["les explications (setup, hold, Docker, tag et digest) : relues, sans preuve automatique",
         "la comparaison avec la largeur d'un cheveu, ordre de grandeur",
         "les couleurs décrites sur les captures d'écran",
         "la généralité « c'est courant » pour un temps de hold négatif"]


def main():
    parser = argparse.ArgumentParser(description="Vérifie les chiffres et les schémas du cahier PDF")
    parser.add_argument("--pdf", type=Path, default=DOC / "cahier.pdf")
    parser.add_argument("--self-test", action="store_true", help="vérifie aussi qu'un chiffre faux est détecté")
    parser.add_argument("-v", "--verbose", action="store_true", help="affiche aussi les contrôles réussis")
    args = parser.parse_args()
    try:
        runs = {v: Run(v) for v in ("base", "clk2p5")}
        pdk = read_pdk()
        text = pdf_text(args.pdf)
        rules = claims(runs, pdk)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Source absente, rien n'est vérifié : {error}", file=sys.stderr)
        return 2
    check_formulas(runs)
    check_pdk(pdk, runs)
    areas = bars(runs)
    problems, checked = check_numbers(text, rules, areas)
    check("Nombres", f"{len({span for span, _ in checked})} nombres du PDF comparés aux sources, aucun oublié", not problems)
    for problem in problems:
        check("Nombres", problem, False)
    check_readability(args.pdf)
    if args.self_test and not problems:
        count, missed = self_test(text, rules, areas)
        check("Auto-test", f"{count} nombres modifiés un par un, tous détectés", not missed, "; ".join(missed[:5]))

    failed = 0
    for section in dict.fromkeys(r[0] for r in results):
        rows = [r for r in results if r[0] == section]
        bad = [r for r in rows if not r[1]]
        failed += len(bad)
        print(f"{section} : {len(rows) - len(bad)} sur {len(rows)} corrects")
        for _, ok, line in (rows if args.verbose else bad):
            print(f"  {'ok    ' if ok else 'ERREUR'} {line}")
    print("Déclarés, non prouvables par un fichier : " + " ; ".join(f"{re.sub(chr(92) * 2, '', p)} ({why})" for p, why in DECLARED))
    print("À relire par un humain : " + " ; ".join(HUMAN))
    print("Résultat : " + ("tout est correct" if not failed else f"{failed} erreur(s)"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
