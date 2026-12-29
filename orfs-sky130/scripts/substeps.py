#!/usr/bin/env python3
"""The sub-steps of an ORFS run: state, time, memory, commands really run, and measures.

Usage: scripts/substeps.py <design> <variant>     prints one line per sub-step

ORFS writes <step>.tmp.log while a step runs and renames it <step>.log at the end, so this
also follows a run that is not finished. Reads files only. Standard library only.
"""
import json
import re
import sys
from pathlib import Path

try:
    from flow_page import ELAPSED, METRICS, number, read_json, read_text, seconds
except ImportError:
    from scripts.flow_page import ELAPSED, METRICS, number, read_json, read_text, seconds

STEPS = """1_1_yosys_canonicalize 1_2_yosys write_binary_libs 1_synth
2_1_floorplan 2_2_floorplan_macro 2_3_floorplan_tapcell 2_4_floorplan_pdn
3_1_place_gp_skip_io 3_2_place_iop 3_3_place_gp 3_4_place_resized 3_5_place_dp
4_1_cts 5_1_grt 5_2_route 5_3_fillcell 6_1_fill 6_report 6_1_merge 6_drc""".split()

# OpenROAD echoes each command at the start of a line. Yosys names its passes instead.
COMMANDS = set("""read_liberty write_liberty_binary link_design read_db read_sdc write_sdc write_db write_def write_verilog write_spef
eliminate_dead_logic initialize_floorplan global_connect repair_tie_fanout replace_arith_modules place_pins global_placement
repair_design repair_timing detailed_placement improve_placement optimize_mirroring check_placement estimate_parasitics
clock_tree_synthesis pin_access global_route detailed_route repair_antennas filler_placement extract_parasitics""".split())
PASSES = "hierarchy proc flatten opt fsm wreduce alumacc share memory techmap dfflibmap abc_new splitnets hilomap insbuf".split()
YOSYS = re.compile(r"^\d+(?:\.\d+)*\. Executing ([A-Z0-9_]+) pass", re.M)
FACTS = {
    "tapcells": r"Inserted (\d+) tapcells",
    "input_buffers": r"Inserted (\d+) \S+ input buffers",
    "output_buffers": r"Inserted (\d+) \S+ output buffers",
    "clock_buffers": r"Created (\d+) clock buffers",
    "drc_total": r"Total violations: (\d+)",
}
PATH = re.compile(r"/\S*/")


def commands(text, yosys):
    if yosys:
        seen = [name.lower() for name in YOSYS.findall(text)]
        return [{"name": name} for name in dict.fromkeys(seen) if name in PASSES]
    found = []
    for line in text.splitlines():
        name, _, rest = line.partition(" ")
        # "global_route" is also the start of report titles such as "detailed place report_...".
        if name in COMMANDS and (not rest or rest[0] in '-/"[' or name in ("link_design", "read_db")):
            rest = PATH.sub("", rest)
            found.append({"name": name, **({"args": rest[:160]} if rest else {})})
    return found


def substeps(logs):
    """Every sub-step in the order of the flow. State: done, running or waiting."""
    steps = []
    for name in STEPS:
        done, running = logs / f"{name}.log", logs / f"{name}.tmp.log"
        state = "done" if done.exists() else "running" if running.exists() else "waiting"
        text = read_text(done if state == "done" else running) if state != "waiting" else ""
        step = {"id": name, "state": state}
        if elapsed := ELAPSED.findall(text):
            step["seconds"] = round(sum(seconds(e[0]) for e in elapsed), 2)
            step["memory_mb"] = round(max(int(e[1]) for e in elapsed) / 1024)
        if found := commands(text, "yosys" in name):
            step["commands"] = found
        values = {key.split("__", 1)[-1]: v for key, v in read_json(logs / f"{name}.json").items()}
        if metrics := {ours: values[key] for ours, key in METRICS.items() if number(values.get(key)) is not None}:
            step["metrics"] = metrics
        facts = {key: int(m[1]) for key, pattern in FACTS.items() if (m := re.search(pattern, text))}
        # In the log, the router recounts its errors at the end of each pass (DRT-0199).
        if name == "5_2_route" and (passes := re.findall(r"DRT-0199\]\s+Number of violations = (\d+)", text)):
            facts["passes"] = [int(p) for p in passes]
        if facts:
            step["facts"] = facts
        steps.append(step)
    return steps


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: scripts/substeps.py <design> <variant>")
    for step in substeps(Path(__file__).resolve().parent.parent / "runs" / "logs" / "sky130hd" / sys.argv[1] / sys.argv[2]):
        names = " ".join(c["name"] for c in step.get("commands", []))
        print(f"{step['id']:24}{step['state']:9}{step.get('seconds', ''):>7}  {json.dumps(step.get('facts', ''))}  {names}")
