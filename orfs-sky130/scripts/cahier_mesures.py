#!/usr/bin/env python3
"""Write the data used by the figures of the PDF notebook.

Usage: scripts/cahier_mesures.py

Reads the `base` and `clk2p5` runs of gcd, and the sky130 PDK inside the ORFS image.
Writes docs/cahier-pdf/mesures.tex and docs/cahier-pdf/inverseur-formes.tex.
Then rebuild the PDF and run scripts/check_cahier.py.
"""
import collections
import json
import re
import subprocess

from flow_page import PROJECT, read_run

RUNS = PROJECT / "runs"
OUT = PROJECT / "docs" / "cahier-pdf"
BASE = "sky130hd/gcd"
VARIANTS = {"A": "base", "B": "clk2p5"}  # A: 1.1 ns, B: 2.5 ns

# Runs inside the image. Prints the metal layers and the shapes of the inverter.
PDK_SCRIPT = r'''
import json, re
import klayout.db as db
P = "/OpenROAD-flow-scripts/flow/platforms/sky130hd/"
tlef = open(P + "lef/sky130_fd_sc_hd.tlef").read()
layers = {}
for name in ("li1", "met1", "met2", "met3", "met4", "met5"):
    body = re.search(rf"^LAYER {name}\s*$(.*?)^END {name}", tlef, re.S | re.M)[1]
    layers[name] = {"dir": re.search(r"DIRECTION (\w+)", body)[1],
                    "thick": float(re.search(r"^\s*THICKNESS ([\d.]+)", body, re.M)[1])}
lay = db.Layout()
lay.read(P + "gds/sky130_fd_sc_hd.gds")
cell = lay.cell("sky130_fd_sc_hd__inv_1")
names = {(64, 20): "nwell", (65, 20): "diff", (66, 20): "poly", (66, 44): "licon",
         (67, 20): "li1", (67, 44): "mcon", (68, 20): "met1"}
shapes = {}
for index in lay.layer_indexes():
    info = lay.get_info(index)
    name = names.get((info.layer, info.datatype))
    if name:
        region = db.Region(cell.begin_shapes_rec(index)).merged()
        shapes[name] = [[[round(p.x * lay.dbu, 3), round(p.y * lay.dbu, 3)] for p in poly.each_point_hull()]
                        for poly in region.each()]
print(json.dumps({"layers": layers, "shapes": shapes}))
'''


def read_pdk():
    """Data from the pinned image, so the drawing uses the same PDK as the runs."""
    digest = re.search(r"sha256:[0-9a-f]{64}", (PROJECT / "scripts" / "run_orfs.sh").read_text())[0]
    out = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", "python3",
                          f"openroad/orfs@{digest}", "-"], input=PDK_SCRIPT, capture_output=True, text=True,
                         check=True, timeout=120)
    return json.loads(out.stdout)


def path_block(report, title):
    """The timing path printed after `title`, up to its slack."""
    start = report.index(title)
    return report[start:report.index("slack (", start)]


def times(block, label):
    """Every number printed on the lines that contain `label`."""
    return [[float(x) for x in re.findall(r"-?\d+\.\d+", line)] for line in block.splitlines() if label in line]


def setup_path(report):
    block = path_block(report, "path_delay max reg to reg")
    before, after = block.split("data arrival time", 1)
    clock = times(before, "/CLK ")[0][1]
    gates = [line for line in before.splitlines() if re.search(r"/(X|Y|Q) \(sky130", line)]
    launch = next(i for i, line in enumerate(gates) if "/Q (" in line)
    capture = times(after, "/CLK ")[0][1]
    return {"lat": clock, "q": float(re.findall(r"-?\d+\.\d+", gates[launch])[1]), "portes": len(gates) - launch - 1,
            "arrivee": times(before + "data arrival time", "data arrival")[0][0], "top": capture,
            "tsetup": -times(after, "library setup time")[0][0], "limite": times(after, "data required time")[0][0]}


def hold_path(report):
    block = path_block(report, "report_checks -path_delay min")
    return {"arrivee": times(block, "data arrival time")[0][0], "top": times(block, "clock reconvergence")[0][1],
            "thold": times(block, "library hold time")[0][0], "limite": times(block, "data required time")[0][0]}


def clock_leaves(netlist):
    """Number of registers driven by each leaf buffer of the clock tree."""
    count = collections.Counter(re.findall(r"\.CLK\s*\(\s*(clknet_2_\d__leaf_clk)\s*\)", netlist))
    return [count[name] for name in sorted(count)]


def french(value, digits, sign=False):
    text = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return text.replace("-", "−").replace(".", "{,}")


def main():
    data = {}  # name -> (raw value, text)

    def put(name, value, digits=2, sign=False):
        data[name] = (f"{value:.6g}", french(value, digits, sign))

    for letter, variant in VARIANTS.items():
        run = read_run(RUNS, "sky130hd", "gcd", variant, None)
        stage = {s["id"]: s for s in run["stages"]}
        report = (RUNS / "reports" / BASE / variant / "6_finish.rpt").read_text()
        put(f"{letter}/T", run["clock"], 1)
        for key, value in setup_path(report).items():
            put(f"{letter}/setup/{key}", value, 0 if key == "portes" else 2)
        put(f"{letter}/setup/slack", run["final"]["setup_ws"], 2, True)
        put(f"{letter}/setup/ecart", abs(run["final"]["setup_ws"]), 2)
        for key, value in hold_path(report).items():
            put(f"{letter}/hold/{key}", value)
        put(f"{letter}/hold/slack", run["final"]["hold_ws"], 2, True)
        area = [stage[i]["metrics"]["area"] for i in "12345"]
        slack = [stage[i]["metrics"]["setup_ws"] for i in "23456"]
        # Expandable lists for pgfplots: (0,value) (1,value) ...
        data[f"{letter}/aires"] = (" ".join(f"({i},{v:.0f})" for i, v in enumerate(area)), "")
        data[f"{letter}/slacks"] = (" ".join(f"({i},{v:.3f})" for i, v in enumerate(slack)), "")
        core = json.loads((RUNS / "logs" / BASE / variant / "6_report.json").read_text())["finish__design__core__area"]
        put(f"{letter}/util/synthese", 100 * area[0] / core, 0)
        put(f"{letter}/util/final", 100 * run["final"]["util"], 0)
        for sid, key in zip([s["id"] for s in run["stages"]], ("synth", "floor", "place", "cts", "route", "fin", "drc")):
            put(f"{letter}/duree/{key}", sum(step["seconds"] for step in stage[sid]["steps"]), 0)
        route = json.loads((RUNS / "logs" / BASE / variant / "5_2_route.json").read_text())
        for i in range(4):
            put(f"{letter}/routeur/{i}", route[f"detailedroute__route__drc_errors__iter:{i}"], 0)
        netlist = (RUNS / "results" / BASE / variant / "6_final.v").read_text()
        for i, registers in enumerate(clock_leaves(netlist)):
            put(f"{letter}/arbre/{i}", registers, 0)
        root = times(path_block(report, "path_delay max reg to reg"), "clkbuf_0_clk/X")[0]
        put(f"{letter}/arbre/tete", root[1])

    pdk = read_pdk()
    for name, layer in pdk["layers"].items():
        put(f"couche/{name}", layer["thick"], 2)

    lines = ["% Fichier produit par scripts/cahier_mesures.py. Ne pas modifier à la main.",
             "% \\val{nom} : valeur brute pour dessiner. \\txt{nom} : même valeur, arrondie, pour lire."]
    lines += [f"\\mesure{{{name}}}{{{raw}}}{{{text}}}" for name, (raw, text) in data.items()]
    (OUT / "mesures.tex").write_text("\n".join(lines) + "\n")

    lines = ["% Fichier produit par scripts/cahier_mesures.py. Ne pas modifier à la main.",
             "% Formes de sky130_fd_sc_hd__inv_1, lues dans le GDS du PDK (licence Apache 2.0), en µm."]
    for name, polygons in pdk["shapes"].items():
        path = "\n  ".join(" -- ".join(f"({x},{y})" for x, y in p) + " -- cycle" for p in polygons)
        lines.append(f"\\expandafter\\def\\csname forme@{name}\\endcsname{{{path}}}")
    (OUT / "inverseur-formes.tex").write_text("\n".join(lines) + "\n")
    print(f"{len(data)} mesures et {sum(map(len, pdk['shapes'].values()))} formes écrites dans {OUT}")


if __name__ == "__main__":
    main()
