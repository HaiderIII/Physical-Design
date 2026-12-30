"""Writes predictor/<design>.csv from the trials: one line per chip, no repeats, and a part "train" or "test" fixed once for all.

Usage: python3 -m predictor.data gcd
The part comes from a hash of the settings, so it never depends on the result, and a new trial does not move the old ones.
Empty setting: the value published by ORFS was used.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ("clock_ns", "CORE_UTILIZATION", "PLACE_DENSITY_LB_ADDON", "CTS_CLUSTER_SIZE")


def rows(design):
    seen = {}
    for line in (ROOT / "runs" / "trials.jsonl").read_text().splitlines():
        trial = json.loads(line)["record"]
        if trial["task"]["design"] != design or trial["verdict"] == "failed":
            continue
        values = [trial["parameters"].get(name) for name in SETTINGS]
        values[0] = values[0] or trial["task"]["clock_ns"]
        key = json.dumps(values)
        part = "test" if int(hashlib.sha256(key.encode()).hexdigest(), 16) % 4 == 0 else "train"
        seen.setdefault(key, [trial["trial"], *("" if v is None else v for v in values), trial["metrics"]["setup_ws_ns"], trial["verdict"], part])
    return list(seen.values())


if __name__ == "__main__":
    chips = rows(sys.argv[1])
    path = Path(__file__).with_name(f"{sys.argv[1]}.csv")
    with open(path, "w", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([["trial", *SETTINGS, "slack_ns", "verdict", "part"], *chips])
    print(f"{path.name}: {len(chips)} chips, {sum(c[-1] == 'test' for c in chips)} for the test")
