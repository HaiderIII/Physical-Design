"""The simple program: a few thresholds on the same text as the LLM. It is the entrant to beat.

Written on 2026-12-30 with the gcd chips known, before any riscv32i report was read. So its score on gcd is the score of
an exercise already corrected; only riscv32i is an exam. Do not change it after that.
"""
import re


def number(pattern, text, default=None):
    found = re.search(pattern, text, re.M)
    return float(found[1]) if found else default


def answer(text):
    parts = dict(re.findall(r"^## ([^\n]+)\n(.*?)(?=\n\n## |\Z)", text, re.M | re.S))

    def quote(title, pattern):
        return [line for line in parts[title].splitlines() if re.search(pattern, line)][:2]

    floor, skew = parts["Constraints check and floorplan"], parts["Final timing, report_clock_skew"]
    paths = parts["Final timing, report_checks -path_delay max"]
    if "missing set_input_delay" in floor:
        return "input_delays_missing", quote("Constraints check and floorplan", "missing set_input_delay")
    if parts["Timing repair after the clock tree"].startswith("(the log"):
        return "repair_off", quote("Final timing, report_worst_slack", "worst slack")
    antenna = parts["Antennas after detailed routing"]
    looked = not any(parts[f"Antennas after {step} routing"].startswith("(the log") for step in ("global", "detailed"))
    if not looked or number(r"Found (\d+) net violations", antenna, 0) > 0:
        return "antenna_repair_off", quote("Antennas after detailed routing", "Found")
    real = number(r"([\d.]+) source latency", skew, 0)
    planned = number(r"clock vclk_\w+ \(rise edge\)\n\s+([\d.]+) +[\d.]+ +clock network delay \(ideal\)", paths)
    if planned is not None and real > 0.1:
        if planned < 0.3 * real:
            return "io_latency_missing", quote("Final timing, report_checks -path_delay max", r"network delay \(ideal\)")
        if real > 1.5 * planned:
            return "bad_clock_tree", quote("Final timing, report_clock_skew", "source latency")
    box = re.search(r"Core BBox: \(\s*([\d.]+)\s+([\d.]+) \) \(\s*([\d.]+)\s+([\d.]+)", floor)
    x0, y0, x1, y1 = map(float, box.groups())
    if max((x1 - x0) / (y1 - y0), (y1 - y0) / (x1 - x0)) > 2:
        return "core_too_long", quote("Constraints check and floorplan", "Core BBox")
    resources = dict(re.findall(r"^(met\d) +[HV] +([\d.]+)", parts["Global routing"], re.M))
    if any(float(resources.get(f"met{n}", 0)) == 0 for n in range(1, 6)):
        return "too_few_layers", quote("Global routing", r"^met\d")
    if number(r"(\d+)% utilization", parts["Cells and area"], 0) > 85:
        return "core_too_full", quote("Cells and area", "utilization")
    if number(r"worst slack max (-?[\d.]+)", parts["Final timing, report_worst_slack"], 0) < 0:
        return "clock_too_fast", quote("Final timing, report_worst_slack", "worst slack")
    return "none", quote("Final timing, report_worst_slack", "worst slack")
