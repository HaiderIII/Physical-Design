"""Are the chips meant to be sound really valid? Exit 1 if one is not: then no faulty chip should be built.

Usage: python3 -m diagnosis.sound <case> [case ...]
"""
import sys

from diagnosis.signs import read

COUNTS = ("detailedroute__route__drc_errors", "detailedroute__antenna__violating__nets", "finish__timing__drv__max_slew", "finish__timing__drv__max_cap")


def sound(case_id):
    data = read(case_id)["data"]
    slacks = [data.get(f"finish__timing__{kind}__ws") for kind in ("setup", "hold")]
    counts = [data.get(key) for key in COUNTS]
    good = None not in slacks + counts and min(slacks) >= 0 and not any(counts) and read(case_id)["klayout"] == "0"
    print(f"{case_id:16} {'sound' if good else 'NOT SOUND'}  setup {slacks[0]}  hold {slacks[1]}  errors {counts}", flush=True)
    return good


if __name__ == "__main__":
    sys.exit(0 if all([sound(name) for name in sys.argv[1:]]) else 1)
