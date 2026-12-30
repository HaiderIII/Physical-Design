"""Check that every signal pin of a hardened block is real metal in its GDS.

A block's LEF tells the top where the pins are. If the GDS draws a pin only on the marker layer
(SKY130: datatype 16) and not on the metal (datatype 20), the wire of the top touches nothing.
The router does not see it: for it, the LEF is the truth. Only LVS of the top, or this check, does.

Usage, inside the ORFS image: python3 check_pins.py block.lef block.gds
Exit code: 0 every pin is covered by metal, 1 at least one is not.
"""

import re
import sys

import klayout.db as db

# GDS layer and datatype of the real metal: SKY130, then GF180.
METAL = {"li1": (67, 20), "met1": (68, 20), "met2": (69, 20), "met3": (70, 20), "met4": (71, 20), "met5": (72, 20),
         "Metal1": (34, 0), "Metal2": (36, 0), "Metal3": (42, 0), "Metal4": (46, 0), "Metal5": (81, 0)}


def pins(lef_path):
    """Yield (pin, layer, box in microns) for each signal pin rectangle."""
    pin = layer = None
    signal = False
    for line in open(lef_path):
        words = line.split()
        if not words:
            continue
        if words[0] == "PIN":
            pin, signal = words[1], False
        elif words[0] == "USE":
            signal = words[1] in ("SIGNAL", "CLOCK")
        elif words[0] == "END" and len(words) > 1 and words[1] == pin:
            pin = None
        elif pin and words[0] == "LAYER":
            layer = words[1]
        elif pin and signal and words[0] == "RECT":
            yield pin, layer, [float(w) for w in words[1:5]]


def main(lef_path, gds_path):
    layout = db.Layout()
    layout.read(gds_path)
    top = layout.top_cell()
    total, bad = 0, []
    for pin, layer, box in pins(lef_path):
        total += 1
        area = db.Box(*[round(value / layout.dbu) for value in box])
        metal = db.Region(top.begin_shapes_rec_touching(layout.layer(*METAL[layer]), area))
        if not (db.Region(area) - metal).is_empty():
            bad.append(pin)
    print("signal pins: %d, covered by metal: %d" % (total, total - len(bad)))
    if bad:
        print("not covered: %s ..." % ", ".join(bad[:5]))
    return 1 if bad or not total else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
