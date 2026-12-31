"""The warning plate on the oven door, under the window.

Build:  NUFLOW_MODULES=warning_plate freecadcmd build_all.py
Test:   freecadcmd test_warning_plate.py

The plate is 20 gauge 304 stainless with safety yellow baked enamel. The
letters are engraved and filled with black enamel. The model shows them as
thin ink on the face, like the front panel's print.

Two stainless blind rivets hold the plate to the door skin. oven.py cuts their
holes in the skin. build() also writes artwork/warning_plate.svg at true size.
"""
import os

import FreeCAD as App
import Part

import lib as L
import params as P

V = App.Vector
SVG_PATH = os.path.join(P.OUT, "artwork", "warning_plate.svg")
MATERIAL = "ss304_20ga_yellow"
X0, Z1 = -P.WARN_PLATE[0] / 2, P.WARN_ZC + P.WARN_PLATE[1] / 2      # top left corner
OVERLAP_OK = ()


def plate():
    """Return the plate and its flat pattern, seen from the front."""
    w, h, r = P.WARN_PLATE
    d = P.WARN_RIVET_HOLE_D
    shape = L.cut_all(L.rrect("y", (0, P.WARN_ZC), w, h, r, (-P.WARN_T, 0)),
                      [L.cyl("y", c, d, (-P.WARN_T - 1, 1)) for c in P.WARN_RIVETS]).Solids[0]
    outline = L.rrect("z", (w / 2, h / 2), w, h, r, (-1, 0))
    outline = L.cut_all(outline, [L.cyl("z", (x - X0, z - Z1 + h), d, (-2, 1)) for x, z in P.WARN_RIVETS])
    face = next(f for f in outline.Faces if f.normalAt(0, 0).z > 0.99 and abs(f.CenterOfMass.z) < 1e-6)
    m = P.MATERIALS[MATERIAL]
    return shape, dict(face=face, bends=[], t=m["t"], r_in=m["r_in"], k=m["k"], material=MATERIAL, size=(w, h), warnings=[])


def rivets():
    """Set blind rivets: a domed head in front, the shank, and the formed end behind the skin."""
    shank, head_d, head_h = P.WARN_RIVET
    blind_d, blind_l = P.WARN_RIVET_BLIND
    y, back = -P.WARN_T, P.SKIN_T
    out = []
    for x, z in P.WARN_RIVETS:
        head = L.cyl("y", (x, z), head_d, (y - head_h, y))
        head = head.makeFillet(0.7, [e for e in head.Edges if e.isClosed() and e.BoundBox.YMax < y - head_h + 1e-6])
        out.append(L.fuse_all([head, L.cyl("y", (x, z), shank, (y, back)), L.cyl("y", (x, z), blind_d, (back, back + blind_l))]))
    return Part.makeCompound(out)


def lettering():
    """The two lines of text and the two upright rules between the text and the rivets."""
    step = (P.WARN_CAP + P.WARN_LINE_GAP) / 2
    out = []
    for i, line in enumerate(P.WARN_LINES):
        entry = dict(name="door_plate_text", text=line, x=0, z=P.WARN_ZC - P.WARN_CAP / 2 + (step if i == 0 else -step),
                     cap=P.WARN_CAP, align="CENTER", gap=P.WARN_TRACK)
        out += L.spaced_text(entry, -P.WARN_T).Solids
    inset, h, w = P.WARN_RULE
    for sx in (-1, 1):
        x = sx * (P.WARN_PLATE[0] / 2 - inset)
        out.append(L.box(x - w / 2, x + w / 2, -P.WARN_T - P.INK_T, -P.WARN_T, P.WARN_ZC - h / 2, P.WARN_ZC + h / 2))
    return Part.makeCompound(out)


def write_artwork(ink, path=SVG_PATH):
    """Write the true-size artwork. One SVG unit is 1 mm. The hole guides are hidden."""
    w, h, r = P.WARN_PLATE
    holes = "".join(f'<circle cx="{x - X0:.3f}" cy="{Z1 - z:.3f}" r="{P.WARN_RIVET_HOLE_D / 2:.3f}"/>' for x, z in P.WARN_RIVETS)
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">',
            "<title>Oven door warning plate</title>",
            "<desc>True size. The background group is safety yellow baked enamel. The lettering group is engraved and filled "
            "with black enamel. The guides group is hidden. It shows the two rivet holes.</desc>",
            f'<g id="background"><rect width="{w:.3f}" height="{h:.3f}" rx="{r}" fill="{P.COLORS["yellow_enamel"]}"/></g>',
            f'<g id="lettering" fill-rule="evenodd" fill="{P.COLORS["ink_black"]}"><path id="door_plate_text" d="{L.svg_path(ink, X0, Z1)}"/></g>',
            f'<g id="guides" display="none" fill="none" stroke="#00A0FF" stroke-width="0.1">{holes}</g>', "</svg>"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


def build():
    pose = L.door_pose()
    shape, flat = plate()
    ink = lettering()
    write_artwork(ink)
    return [
        L.part("door_plate", "door", shape, MATERIAL, "sheet_metal", flat, pose=pose,
               note="Baked enamel and engraving, rated above the oven's highest setting. No vinyl"),
        L.part("door_plate_rivets", "door", rivets(), "stainless_rod", "bought", pose=pose,
               note="1/8 inch 304 blind rivets. Inspect the inside of the door before drilling"),
        L.part("door_plate_text", "door", ink, "ink_black", "print", pose=pose, note="Engraved and filled"),
    ]
