#!/usr/bin/env python3
"""Build a local page that shows the ORFS flow stages and compares runs.

Usage: scripts/flow_page.py            write runs/suivi.html once
       scripts/flow_page.py --watch    rewrite it every 2 s, to follow a run live
       scripts/flow_page.py --open     also open it in the browser

Reads only files written by ORFS and `docker inspect`. Standard library only.
A metric that is missing is shown as unknown, never as 0.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import time
import webbrowser
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
CONTAINER = "orfs_sky130"  # name set by run_orfs.sh

# id, name, output that proves the stage finished, view_gui.sh stage, what it does
STAGES = [
    ("1", "Synthèse", "results/1_synth.odb", None, "Le Verilog devient une liste de portes."),
    ("2", "Floorplan", "results/2_floorplan.odb", "floorplan", "Taille, rangées et grille d'alimentation."),
    ("3", "Placement", "results/3_place.odb", "place", "Chaque porte trouve sa place."),
    ("4", "Horloge", "results/4_cts.odb", "cts", "L'arbre d'horloge atteint les registres."),
    ("5", "Routage", "results/5_route.odb", "route", "Les vrais fils relient les portes."),
    ("6", "Finition", "results/6_final.gds", "final", "Remplissage, mesure des fils, GDS."),
    ("drc", "DRC", "reports/6_drc_count.rpt", None, "Règles de dessin, vérifiées par KLayout."),
]
# our name -> ORFS metric, without its stage prefix
METRICS = {
    "setup_ws": "timing__setup__ws",
    "setup_tns": "timing__setup__tns",
    "hold_ws": "timing__hold__ws",
    "area": "design__instance__area__stdcell",
    "count": "design__instance__count__stdcell",
    "util": "design__instance__utilization__stdcell",
    "power": "power__total",
    "fmax": "timing__fmax",
    "setup_viol": "timing__drv__setup_violation_count",
    "router_drc": "route__drc_errors",
    "wirelength": "route__wirelength",
}
IMAGES = [
    ("final_all.webp", "Puce entière"),
    ("final_placement.webp", "Placement"),
    ("final_worst_path.webp", "Chemin critique"),
    ("final_clocks.webp", "Horloge"),
    ("final_congestion.webp", "Congestion"),
    ("final_ir_drop.webp", "Chute de tension"),
]
ELAPSED = re.compile(r"Elapsed time: ([\d:.]+)\[h:\]min:sec.*?Peak memory: (\d+)KB")


def stage_of(filename):
    return "drc" if filename.startswith("6_drc") else filename[0]


def read_text(path):
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}  # absent, or being written right now


def seconds(text):
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def active_run(runs_dir):
    """Design, variant and start time of the container writing in runs_dir, if any."""
    try:
        out = subprocess.run(["docker", "inspect", CONTAINER], capture_output=True, text=True, timeout=10)
        info = json.loads(out.stdout)[0] if out.returncode == 0 else None
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None
    if not info or not info["State"]["Running"]:
        return None
    # Since the test bench, a run mounts the folders of its own variant, not the whole runs/.
    if not any(Path(m.get("Source", "/")).resolve().is_relative_to(runs_dir) for m in info["Mounts"]):
        return None
    env = dict(e.split("=", 1) for e in info["Config"]["Env"] if "=" in e)
    started = datetime.datetime.fromisoformat(info["State"]["StartedAt"][:19] + "+00:00").timestamp()
    return {"design": env.get("DESIGN"), "variant": env.get("FLOW_VARIANT"), "started": started}


def read_run(runs_dir, platform, design, variant, active):
    base = f"{platform}/{design}/{variant}"
    logs, reports, results = (runs_dir / kind / base for kind in ("logs", "reports", "results"))
    live = bool(active and active["design"] == design and active["variant"] == variant)

    steps, metrics = {s[0]: [] for s in STAGES}, {s[0]: {} for s in STAGES}
    for path in sorted(logs.glob("[1-6]_*.log")):
        found = ELAPSED.findall(read_text(path))
        if found:
            steps[stage_of(path.name)].append(
                {"name": path.stem, "seconds": round(sum(seconds(f[0]) for f in found), 2),
                 "memory_mb": round(max(int(f[1]) for f in found) / 1024)})
    for path in sorted(logs.glob("[1-6]_*.json")):
        values = {key.split("__", 1)[-1]: v for key, v in read_json(path).items()}
        for name, key in METRICS.items():
            if number(values.get(key)) is not None:
                metrics[stage_of(path.name)][name] = values[key]

    # A stage is finished when its output exists and is not older than the output of
    # the stage before. During a live run, an output older than the container belongs
    # to a previous run, unless a later stage is newer.
    times = []
    for _, _, output, _, _ in STAGES:
        kind, name = output.split("/")
        path = {"results": results, "reports": reports}[kind] / name
        times.append(path.stat().st_mtime if path.exists() else None)
    if live:
        done = [any(t is not None and t >= active["started"] for t in times[i:]) for i in range(len(times))]
    else:
        done = [t is not None and (i == 0 or t >= (times[i - 1] or 0)) for i, t in enumerate(times)]
    stages, blocked = [], False
    for (sid, name, _, gui, text), ok in zip(STAGES, done):
        if ok and not blocked:
            state = "done"
        elif blocked:
            state = "waiting"
        else:
            state, blocked = ("running" if live else "stopped"), True
        shown = state == "done"
        stages.append({"id": sid, "name": name, "text": text, "gui": gui, "state": state,
                       "steps": steps[sid] if shown else [], "metrics": metrics[sid] if shown else {},
                       "seconds": round(sum(s["seconds"] for s in steps[sid]), 1) if shown and steps[sid] else None})

    final = dict(stages[5]["metrics"])
    final["router_drc"] = stages[4]["metrics"].get("router_drc")
    final["wirelength"] = stages[4]["metrics"].get("wirelength")
    count = read_text(reports / "6_drc_count.rpt").strip()
    final["klayout_drc"] = int(count) if stages[6]["state"] == "done" and count.isdigit() else None
    clock = re.search(r"create_clock .*?-period ([\d.]+)", read_text(results / "1_synth.sdc"))
    suffix = "" if variant == "base" else f"_{variant}"
    run_log = runs_dir / f"{design}{suffix}_run.log"
    errors = []
    if not live and any(s["state"] == "stopped" for s in stages):
        lines = read_text(run_log).splitlines()
        errors = [l for l in lines if re.search(r"error|killed", l, re.I)][-4:] or lines[-4:]
    try:
        when = max(p.stat().st_mtime for p in logs.iterdir())
    except (OSError, ValueError):
        when = 0
    verdict, reasons = judge(stages, final, live)
    return {"id": base, "platform": platform, "design": design, "variant": variant, "live": live,
            "started": active["started"] if live else None, "when": when,
            "clock": float(clock.group(1)) if clock else None, "stages": stages, "final": final,
            "verdict": verdict, "reasons": reasons, "errors": [e[:300] for e in errors],
            "log": run_log.name if run_log.exists() else None,
            "images": [{"src": f"reports/{base}/{f}?{int(when)}", "name": n}
                       for f, n in IMAGES if stages[5]["state"] == "done" and (reports / f).exists()]}


def judge(stages, final, live):
    """Verdict of docs/plan.md: failed, infeasible or valid."""
    if live:
        return "running", []
    stopped = [s["name"] for s in stages if s["state"] == "stopped"]
    if stopped:
        return "failed", [f"arrêté à l'étape {stopped[0]}"]
    needed = {"setup_ws": "slack setup", "hold_ws": "slack hold",
              "router_drc": "DRC du routeur", "klayout_drc": "DRC KLayout"}
    missing = [label for key, label in needed.items() if final.get(key) is None]
    if missing:
        return "failed", ["mesure absente : " + ", ".join(missing)]
    reasons = []
    if final["setup_ws"] < 0:
        reasons.append("setup non tenu")
    if final["hold_ws"] < 0:
        reasons.append("hold non tenu")
    if final["router_drc"] or final["klayout_drc"]:
        reasons.append("erreurs DRC")
    return ("infeasible", reasons) if reasons else ("valid", [])


def collect(runs_dir):
    active = active_run(runs_dir)
    found = {p.relative_to(runs_dir / "logs").parts for p in runs_dir.glob("logs/*/*/*") if p.is_dir()}
    runs = [read_run(runs_dir, *parts, active) for parts in sorted(found)]
    return sorted(runs, key=lambda r: (r["design"], r["variant"] != "base", r["when"]))


def write_page(runs_dir, watching):
    data = {"runs": collect(runs_dir), "watching": watching, "generated": time.time()}
    template = (PROJECT / "scripts" / "flow_page.html").read_text()
    page = template.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    out = runs_dir / "suivi.html"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(page)
    os.replace(tmp, out)  # the browser never sees half a page
    return out, data


def main():
    parser = argparse.ArgumentParser(description="Page de suivi du flow ORFS")
    parser.add_argument("--runs", type=Path, default=PROJECT / "runs", help="dossier runs/ à lire")
    parser.add_argument("--watch", action="store_true", help="mettre à jour toutes les 2 s")
    parser.add_argument("--open", action="store_true", help="ouvrir dans le navigateur")
    args = parser.parse_args()
    runs_dir = args.runs.resolve()
    if not runs_dir.is_dir():
        parser.error(f"dossier absent : {runs_dir}")
    out, data = write_page(runs_dir, args.watch)
    print(f"{out} ({len(data['runs'])} runs)")
    if args.open:
        webbrowser.open(out.as_uri())
    if args.watch:
        print("Mise à jour toutes les 2 s. Ctrl+C pour arrêter.")
        try:
            while True:
                time.sleep(2)
                write_page(runs_dir, True)
        except KeyboardInterrupt:
            write_page(runs_dir, False)
            print()


if __name__ == "__main__":
    main()
