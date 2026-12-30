"""What an entrant may read about one chip: a list of allowed lines, never the whole logs.

Usage: python3 -m diagnosis.evidence <case>      prints the text shown to the entrant
The logs also print settings ("-aspect_ratio 10"), paths and names of clock buffers to use. Those lines would give the
answer without any reasoning, so only the lines allowed here are shown, and check() refuses a text that still has one.
"""
import re
import sys

from diagnosis.build import OUT
from diagnosis.faults import CASES

FORBIDDEN = re.compile(r"/work|/OpenROAD|SKIP_|\bsdc\b|diagnosis|-aspect_ratio|-utilization|-buf_list|-density|routing layer:|"
                       r"aspect ratio|using utilization|will be used for CTS|Root buffer|Sink buffer|Characterization buffer", re.I)
REPAIR = r"^\s+0\*|^\s+final \| +\d+ \||^\[\w+ RSZ-(?!050\d|2024|0042|015\d|0160)\d+\]"
ANTENNA = r"^\[\w+ (GRT-0012|GRT-0302|ANT-000[12])\]"
FINAL = ["report_tns", "report_worst_slack", "report_clock_min_period", "report_clock_skew", "report_checks -path_delay max",
         "report_checks -path_delay min", "max_slew_violation_count", "max_cap_violation_count", "setup_violation_count",
         "hold_violation_count", "report_power"]


def lines(text, pattern):
    return [line.rstrip() for line in text.splitlines() if re.search(pattern, line)]


def last_block(text, start, end):
    """Lines from the last one that matches start to the next one that matches end."""
    rows = text.splitlines()
    begins = [i for i, row in enumerate(rows) if re.search(start, row)]
    if not begins:
        return []
    stop = next((i for i in range(begins[-1] + 1, len(rows)) if re.search(end, rows[i])), len(rows) - 1)
    return [row.rstrip() for row in rows[begins[-1]:stop + 1]]


def sections(text):
    """The parts of 6_finish.rpt: title -> content."""
    found = re.findall(r"^=+\nfinish ([^\n]+)\n-+\n(.*?)(?=^=+\n|\Z)", text, re.M | re.S)
    return {title: body.strip("\n") for title, body in found}


def evidence(case):
    logs, reports = (OUT / case.id / kind / "sky130hd" / case.design / "base" for kind in ("logs", "reports"))

    def log(name):
        return (logs / f"{name}.log").read_text(errors="replace")

    floorplan, cts, grt, route, end = (log(n) for n in ("2_1_floorplan", "4_1_cts", "5_1_grt", "5_2_route", "6_report"))
    final = sections((reports / "6_finish.rpt").read_text())
    header = "   Iter   | Removed | Resized | Inserted | Cloned |  Pin  |   Area   |    WNS   |    TNS     |  Viol  |  Worst"
    parts = [
        ("Constraints check and floorplan", lines(floorplan, r"^Warning: There (is|are)|^\[INFO IFP-010[0-5]\]")),
        ("Timing repair before placement", lines(floorplan, REPAIR)),
        ("Clock tree", lines(cts, r"^\[INFO CTS-00(10|18|12|13|16|17|99)\]|^\[INFO CTS-010[0-2]\]")),
        ("Timing repair after the clock tree", lines(cts, REPAIR)),
        ("Global routing", last_block(grt, r"congestion report:", r"^Total ") + lines(grt, r"^\[INFO GRT-0018\]")),
        ("Timing repair after global routing", lines(grt, REPAIR)),
        ("Antennas after global routing", lines(grt, ANTENNA)),
        ("Detailed routing", lines(route, r"Number of violations =")[-1:] + last_block(route, r"^Total wire length =", r"^Total number of vias")),
        ("Antennas after detailed routing", lines(route, ANTENNA)),
        ("Cells and area", last_block(end, r"^Cell type report", r"^\s+Total") + lines(end, r"^Design area")),
        ("Supply", lines(end, r"^(Net  |Worstcase IR drop|Percentage drop)")),
        ("Drawing rules, final check", [f"violations: {(reports / '6_drc_count.rpt').read_text().strip()}"]),
        *((f"Final timing, {title}" if "power" not in title else "Final power", final.get(title, "").splitlines()) for title in FINAL),
    ]
    text = "\n\n".join(f"## {title}\n" + ("\n".join(([header] if "repair" in title and any("|" in r for r in rows) else []) + rows)
                                        if rows else "(the log has no such line)") for title, rows in parts)
    check(text, case)
    return text


def check(text, case):
    found = FORBIDDEN.search(text) or next((re.search(re.escape(k), text) for k in case.settings if k in text), None)
    if found:
        raise ValueError(f"{case.id}: the text shown gives the answer away: {found[0]!r}")


def finished(case):
    return (OUT / case.id / "reports" / "sky130hd" / case.design / "base" / "6_drc_count.rpt").exists()


if __name__ == "__main__":
    print(evidence(next(c for c in CASES if c.id == sys.argv[1])))
