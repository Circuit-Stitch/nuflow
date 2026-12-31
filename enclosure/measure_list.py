"""List the oven values to measure when the oven arrives.

    python3 measure_list.py            every guess and drawing estimate for the oven
    python3 measure_list.py --parts    the same for the bought parts
    python3 measure_list.py --json     a template for measured.json, with the current values

Put the measured values in measured.json. They replace the values in params.py.
"""
import json
import sys

import params as P

# Measure these first. The layout depends on them.
FIRST = {
    "BAY_H": "Decides whether the electronics fit under the chamber. The layout needs about 54. Measure at every wire, bracket and duct",
    "BAY_D": "Decides whether the electronics fit under the chamber. The layout needs 442. Look for the motor, its duct and the element terminals",
    "REAR_LIP_H": "Decides how much of the floor's rear lip to trim for the fittings",
    "STRIP_H": "Decides the panel height. The emergency stop body needs at least 51.4",
    "STRIP_PROJ": "Sets the gap between the door and the body, and the door switch position",
    "DOOR_T": "Sets the gap between the door and the body, and the door switch position",
    "HINGE_Y": "Decides whether the open door clears the NUFLOW panel",
    "HINGE_UP": "Decides whether the open door clears the NUFLOW panel",
    "SKIN_T": "Sets the panel width and the grip of the rivet nuts",
    "CHAMBER_Z0": "Sets the space above the panel wiring",
    "FAN_X": "Centers the baffle",
    "FAN_Z": "Centers the baffle",
    "ELEMENT_D": "Decides whether the baffle blocks direct infrared",
    "DOOR_BAND_D": "Decides how the warning plate is fixed. Look for glass, springs and arms before drilling",
    "ELEMENT_Y0": "Decides whether the high-limit bulb is near the element",
}


def main():
    kind = "bought" if "--parts" in sys.argv else "oven"
    rows = P.to_measure(kind)
    if "--json" in sys.argv:
        print(json.dumps({n: v for n, v, _, _ in rows}, indent=1))
        return
    order = list(FIRST)
    if kind == "oven":
        first = sorted((r for r in rows if r[0] in FIRST), key=lambda r: order.index(r[0]))
        print("Measure first")
        for name, value, tag, note in first:
            print(f"  [ ] {name:16} {value!s:8} {tag:8} {note}. {FIRST[name]}.")
        rows = [r for r in rows if r[0] not in FIRST]
    for wanted in (P.GUESS, P.DRAWING):
        print({"GUESS": "\nGuesses", "DRAWING": "\nScaled from the drawing, within about 3 mm"}[wanted])
        for name, value, tag, note in rows:
            if tag == wanted:
                value = f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
                print(f"  [ ] {name:18} {value:24} {note}")
    done = [n for n, r in P.REGISTRY.items() if r["kind"] == kind and r["tag"] == "MEASURED"]
    print(f"\n{len(P.to_measure(kind))} values to measure. {len(done)} already measured. Units are mm.")


if __name__ == "__main__":
    main()
