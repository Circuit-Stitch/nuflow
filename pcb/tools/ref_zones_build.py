#!/usr/bin/env python3
"""Build ref_zones, the board with three reference sections.

The board has 2 layers, 2 oz copper and 0.8 mm thickness. Two copies are bolted
together to make one 1.6 mm reference.

Run this script with the Python that ships inside KiCad 10. It has no GUI.
It overwrites pcb/ref_zones and three footprints in pcb/lib/nuflow.pretty.
The board has manual edits, so the script needs one of these options:

    --export-only            check and export the saved board, and change no design file
    --discard-manual-edits   replace the board, then check and export it

The zip name includes the revision from the board's title block.
Shared geometry helpers and the stackup come from ref_boards_build.py.
All dimensions are in millimeters. The board origin is the top left corner.
"""

import json
import math
import sys

import pcbnew

import ref_boards_build as rb

PROJ = "ref_zones"
LAYERS = 2
REV = "1"
STACKED = 2
# OSH Park 2 oz, 0.8 mm service. The dielectric loss is a typical value.
rb.BOARDS[LAYERS] = dict(copper=[0.0711] * 2, price=5, rule=0.1524, ring=0.127, drill=0.254,
                         diel=[("core", 0.711, "VT-47", 4.27, 0.02)])
W, H, CORNER_R = 46.0, 53.0, 2.0
SECTION_H, SLOT_W = 16.0, 2.5
SLOT_X = (13.5, 35.5)
COPPER_X = (13.5, 35.5)
PULLBACK = 0.5
CLAMP_X = 18.0
LACE_X, WEAVE_X = 2.5, (6.0, 11.0)
M3_X = (5.0, 41.5)

# A square grid with this line and gap covers half of the area.
HATCH_GAP = 1.0
HATCH_LINE = HATCH_GAP * (math.sqrt(2) - 1)

SECTIONS = [
    dict(name="LIGHT", layers=[0], clamp="Front", stitch=None),
    dict(name="MEDIUM", layers=[0], clamp="Front", stitch=None),
    dict(name="HEAVY", layers=[0, 1], clamp="All", stitch="dense"),
]
for i, s in enumerate(SECTIONS):
    s["y"] = SECTION_H / 2 + i * (SECTION_H + SLOT_W)
    s["net"] = "/" + s["name"]
SLOT_Y = [SECTION_H + SLOT_W / 2 + i * (SECTION_H + SLOT_W) for i in range(2)]


def write_footprints():
    small = rb.CLAMP_DRILL + 0.6
    sizes = {"Front": (rb.LANDING_D, small, small),
             "All": (rb.LANDING_D,) * 3}
    for kind, (front, inner, back) in sizes.items():
        name = f"RefZone_BeadClamp_M2_{kind}"
        stack = "" if front == inner == back else (
            ' (padstack (mode front_inner_back)'
            f' (layer "Inner" (shape circle) (size {inner} {inner}))'
            f' (layer "B.Cu" (shape circle) (size {back} {back})))')
        body = (f'  (pad "1" thru_hole circle (at 0 0) (size {front} {front})'
                f' (drill {rb.CLAMP_DRILL}) (layers "*.Cu" "*.Mask")'
                f' (remove_unused_layers no) (zone_connect 2){stack})\n'
                + rb.fp_circle(2.5, "F.Fab")
                + rb.fp_circle(0.5, "F.Fab", x=-rb.BEAD_OFFSET))
        (rb.FP_LIB / f"{name}.kicad_mod").write_text(rb.footprint(
            name, f"Plated M2 clamp hole, copper pad diameters {front} front,"
            f" {inner} inner, {back} back. No solder paste.", body, rb.LANDING_D / 2 + 0.15))

    # The slot is an unplated drill slot, so the board outline stays one closed shape.
    length, name = SLOT_X[1] - SLOT_X[0], "RefZone_Slot"
    text = rb.footprint(name, f"Unplated drill slot, {length} x {SLOT_W} mm",
                        f'  (pad "" np_thru_hole oval (at 0 0) (size {length} {SLOT_W})'
                        f' (drill oval {length} {SLOT_W}) (layers "*.Cu" "*.Mask"))\n', 1)
    for side in ("F", "B"):
        x, y = length / 2 + 0.1, SLOT_W / 2 + 0.1
        old = rb.fp_circle(1, f"{side}.CrtYd", 0.05)
        assert old in text
        text = text.replace(old, f'  (fp_rect (start {-x} {-y}) (end {x} {y}) (stroke'
                            f' (width 0.05) (type solid)) (fill no) (layer "{side}.CrtYd"))\n')
    (rb.FP_LIB / f"{name}.kicad_mod").write_text(text)


def parts():
    """Return every footprint as (ref, symbol, value, footprint, board xy, sheet xy)."""
    out = []
    for i, (x, y) in enumerate([(x, y) for y in SLOT_Y for x in M3_X]):
        out.append((f"H{i + 1}", "UnplatedHole", "M3 standoff", "RefBoard_Standoff_M3",
                    (x, y), (45.72 + 25.4 * i, 53.34)))
    for i, y in enumerate(SLOT_Y):
        out.append((f"H{i + 5}", "UnplatedHole", "Slot", "RefZone_Slot",
                    (sum(SLOT_X) / 2, y), (147.32 + 25.4 * i, 53.34)))
    n = 7
    for row, s in enumerate(SECTIONS):
        sy = 81.28 + 30.48 * row
        for i, (kind, x, y) in enumerate([
                ("Lace_1.5mm", LACE_X, s["y"] - 2.2), ("Lace_1.5mm", LACE_X, s["y"] + 2.2),
                ("Weave_3mm", WEAVE_X[0], s["y"]), ("Weave_3mm", WEAVE_X[1], s["y"])]):
            out.append((f"H{n}", "UnplatedHole", kind.replace("_", " "),
                        f"RefBoard_{kind}", (x, y), (45.72 + 25.4 * i, sy)))
            n += 1
        out.append((f"TC{row + 1}", "BeadClamp", f"Type K bead, {s['name']}",
                    f"RefZone_BeadClamp_M2_{s['clamp']}", (CLAMP_X, s["y"]), (172.72, sy)))
    return out


def write_schematic():
    root, body = rb.uid(PROJ, "root"), ""

    def text(t, x, y):
        t = t.replace("\n", "\\n")
        return (f'(text "{t}" (exclude_from_sim no) (at {x:g} {y:g} 0)'
                f' {rb.effects(1.5, "left top")} (uuid "{rb.uid(PROJ, "text", x, y)}"))\n')

    for ref, sym, value, fp, _, (x, y) in parts():
        clamp = sym == "BeadClamp"
        body += rb.sch_symbol(PROJ, root, ref, sym, value, fp, x, y,
                              val_dy=-7.62 if clamp else 5.08)
    for i, s in enumerate(SECTIONS):
        x, y = 172.72, 81.28 + 30.48 * i + 5.08
        body += (f'(wire (pts (xy {x:g} {y:g}) (xy {x + 25.4:g} {y:g})) (stroke (width 0)'
                 f' (type default)) (uuid "{rb.uid(PROJ, "wire", i)}"))\n'
                 f'(label "{s["name"]}" (at {x + 5.08:g} {y:g} 0)'
                 f' {rb.effects(1.27, "left bottom")} (uuid "{rb.uid(PROJ, "label", i)}"))\n')
        body += rb.sch_symbol(PROJ, root, f"#FLG0{i + 1}", "CopperDriven", "CopperDriven",
                              "", x + 25.4, y, val_dy=-5.08)
        body += text(["One hatched layer, top.\\nAbout 50% copper. No vias.",
                      "Solid top, bare bottom.\\nNo vias.",
                      "Solid top and bottom.\\nDense vias."][i], 215.9, y - 5.08)
    body += text("Standoff holes and thermal slots, unplated", 38.1, 40.64)
    body += text("Cable strain relief, unplated. One row for each section.", 38.1, 68.58)
    body += text("The three nets must stay isolated from each other and from the chassis.\n"
                 "Do not use solder. It melts in use.", 38.1, 167.64)
    (rb.PCB_DIR / PROJ / f"{PROJ}.kicad_sch").write_text(
        '(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")\n'
        f'(uuid "{root}") (paper "A4")\n(title_block (title "Nuflow three-section'
        ' reference board") (rev "' + REV + '") (comment 1 "Holds three type K beads inside the'
        f' reflow oven"))\n(lib_symbols {rb.symbol_defs("nuflow_ref:")})\n{body}'
        '(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')


def rounded(x1, y1, x2, y2, r):
    pts = []
    for cx, cy, start in [(x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                          (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)]:
        for i in range(13):
            a = math.radians(start + 7.5 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def add_outline(board, x1, y1, x2, y2, r):
    def add(kind, *p):
        s = pcbnew.PCB_SHAPE(board, kind)
        if len(p) == 3:
            s.SetArcGeometry(*[rb.pt(*q) for q in p])
        else:
            s.SetStart(rb.pt(*p[0])), s.SetEnd(rb.pt(*p[1]))
        s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)
    k = r * (1 - math.sqrt(0.5))
    for a, b in [((x1 + r, y1), (x2 - r, y1)), ((x2, y1 + r), (x2, y2 - r)),
                 ((x2 - r, y2), (x1 + r, y2)), ((x1, y2 - r), (x1, y1 + r))]:
        if math.dist(a, b) > 1e-6:
            add(pcbnew.SHAPE_T_SEGMENT, a, b)
    for p in [((x2 - r, y1), (x2 - k, y1 + k), (x2, y1 + r)),
              ((x2, y2 - r), (x2 - k, y2 - k), (x2 - r, y2)),
              ((x1 + r, y2), (x1 + k, y2 - k), (x1, y2 - r)),
              ((x1, y1 + r), (x1 + k, y1 + k), (x1 + r, y1))]:
        add(pcbnew.SHAPE_T_ARC, *p)


def spread(a, b, pitch):
    n = round((b - a) / pitch)
    return [a + (b - a) * i / n for i in range(n + 1)]


def via_points(s):
    if not s["stitch"]:
        return []
    inset = 0.75
    x1, x2 = COPPER_X[0] + inset, COPPER_X[1] - inset
    y1, y2 = s["y"] - SECTION_H / 2 + PULLBACK + inset, s["y"] + SECTION_H / 2 - PULLBACK - inset
    pitch = 1.5
    xs, ys = spread(x1, x2, pitch), spread(y1, y2, pitch)
    pts = [(x, y) for x in xs for y in ys
           if s["stitch"] == "dense" or x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]
    clear = rb.LANDING_D / 2 + rb.VIA_D / 2 + 0.2
    return [p for p in pts if math.dist(p, (CLAMP_X, s["y"])) >= clear]


def write_board():
    path = rb.PCB_DIR / PROJ / f"{PROJ}.kicad_pcb"
    path.unlink(missing_ok=True)
    board = pcbnew.NewBoard(str(path))
    board.SetCopperLayerCount(LAYERS)
    board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(rb.thickness(LAYERS)))
    board.GetTitleBlock().SetTitle("Nuflow three-section reference board")
    board.GetTitleBlock().SetRevision(REV)
    cu = rb.copper_layers(board, LAYERS)
    nets = {}
    for s in SECTIONS:
        nets[s["name"]] = pcbnew.NETINFO_ITEM(board, s["net"])
        board.Add(nets[s["name"]])

    add_outline(board, 0, 0, W, H, CORNER_R)

    for ref, _, value, fp_name, xy, _ in parts():
        fp = pcbnew.FootprintLoad(str(rb.FP_LIB), fp_name)
        fp.SetFPID(pcbnew.LIB_ID("nuflow", fp_name))
        fp.SetReference(ref), fp.SetValue(value), fp.SetPosition(rb.pt(*xy))
        fp.SetPath(pcbnew.KIID_PATH(f"/{rb.uid(PROJ, ref)}"))
        fp.SetSheetname("/"), fp.SetSheetfile(f"{PROJ}.kicad_sch")
        board.Add(fp)
        for pad in fp.Pads():
            if pad.GetNumber():
                pad.SetNet(nets[SECTIONS[int(ref[2:]) - 1]["name"]])

    for s in SECTIONS:
        net = nets[s["name"]]
        for x, y in via_points(s):
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(rb.pt(x, y)), v.SetDrill(pcbnew.FromMM(rb.VIA_DRILL))
            v.SetWidth(pcbnew.FromMM(rb.VIA_D)), v.SetNet(net)
            board.Add(v)
        z = pcbnew.ZONE(board)
        lset = pcbnew.LSET()
        for l in s["layers"]:
            lset.AddLayer(cu[l])
        z.SetLayerSet(lset)
        z.Outline().NewOutline()
        for x, y in rounded(COPPER_X[0], s["y"] - SECTION_H / 2 + PULLBACK, COPPER_X[1],
                            s["y"] + SECTION_H / 2 - PULLBACK, 1.0):
            z.Outline().Append(rb.pt(x, y))
        z.SetNet(net), z.SetZoneName(s["name"])
        z.SetLocalClearance(0), z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        if s["name"] == "LIGHT":
            z.SetFillMode(pcbnew.ZONE_FILL_MODE_HATCH_PATTERN)
            z.SetHatchThickness(pcbnew.FromMM(HATCH_LINE))
            z.SetHatchGap(pcbnew.FromMM(HATCH_GAP))
            z.SetHatchOrientation(pcbnew.EDA_ANGLE(45, pcbnew.DEGREES_T))
        board.Add(z)

        rb.add_text(board, f"ZONE {SECTIONS.index(s) + 1}", 41, s["y"] - 1.0, 1.0)
        rb.add_text(board, s["name"], 41, s["y"] + 1.0, 1.0)
        rb.add_arrow(board, 0.7, 4.1, s["y"])
        rb.add_arrow(board, 7.8, 9.2, s["y"], head=0.5, layer=pcbnew.B_SilkS)
    rb.add_text(board, "CABLES", 5.5, 2.6, 1.0)
    rb.add_text(board, "NUFLOW", 5.5, H - 2.6, 1.0)
    for text, y, h in [("NUFLOW", 4.0, 2.0), ("3-ZONE REFERENCE", 7.4, 1.2),
                       ("ONE BOARD, DO NOT SPLIT", 10.4, 1.0),
                       ("USE TWO, SAME SIDE UP", 13.0, 1.0)]:
        rb.add_text(board, text, 32.5, y, h, pcbnew.B_SilkS)
    board.Save(str(path))

    # pcbnew cannot write a stackup from Python, so insert it as text and reload.
    text = path.read_text()
    assert "(stackup" not in text and text.count("(setup") == 1
    path.write_text(text.replace("(setup", "(setup " + rb.stackup_text(LAYERS), 1))
    board = pcbnew.LoadBoard(str(path))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(path))


def report():
    """Measure the saved copper and calculate each section's heat capacity."""
    board = pcbnew.LoadBoard(str(rb.PCB_DIR / PROJ / f"{PROJ}.kicad_pcb"))
    b, cu = rb.BOARDS[LAYERS], rb.copper_layers(board, LAYERS)
    section = (COPPER_X[1] - COPPER_X[0]) * SECTION_H
    out = {"price_usd_for_3": round(W * H / 645.16 * b["price"], 2)}
    for s in SECTIONS:
        zone = [z for z in board.Zones() if z.GetZoneName() == s["name"]][0]
        clamp = [f for f in board.GetFootprints()
                 if f.GetValue().endswith(s["name"])][0].Pads()[0]
        vias = [v for v in board.GetTracks() if v.GetNetname() == s["net"]]
        volume, areas, pieces = 0, [], []
        for i, l in enumerate(cu):
            poly = pcbnew.SHAPE_POLY_SET()
            if i in s["layers"]:
                poly.Append(zone.GetFilledPolysList(l))
                pieces.append(poly.OutlineCount())
            clamp.TransformShapeToPolygon(poly, l, 0, 5000, pcbnew.ERROR_INSIDE)
            for v in vias:
                v.TransformShapeToPolygon(poly, l, 0, 5000, pcbnew.ERROR_INSIDE)
            poly.Simplify()
            a = poly.Area() / 1e12 - math.pi * (rb.CLAMP_DRILL / 2) ** 2 \
                - len(vias) * math.pi * (rb.VIA_DRILL / 2) ** 2
            areas.append(round(a, 1))
            volume += a * b["copper"][i]
        holes = math.pi * (rb.CLAMP_DRILL / 2) ** 2 + len(vias) * math.pi * (rb.VIA_DRILL / 2) ** 2
        fr4 = (section - holes) * sum(d[1] for d in b["diel"]) / 1000 * rb.CV_FR4
        copper = volume / 1000 * rb.CV_COPPER
        out[s["name"]] = {
            "vias": len(vias), "copper_mm2": areas, "pour_pieces": pieces,
            "top_cover": round(areas[0] / ((COPPER_X[1] - COPPER_X[0]) * (SECTION_H - 1)), 3),
            "J_per_K": round(fr4 + copper, 3),
            "J_per_cm2_K": round((fr4 + copper) / section * 100, 4),
            "stacked_J_per_cm2_K": round(STACKED * (fr4 + copper) / section * 100, 4)}
    return out


def main():
    if "--export-only" in sys.argv:
        rb.check_and_export(PROJ, LAYERS)
        return
    if "--discard-manual-edits" not in sys.argv:
        raise SystemExit("ref_zones has manual edits. Use --export-only to export them, or --discard-manual-edits to replace them.")
    write_footprints()
    rb.write_project(PROJ, LAYERS)
    write_schematic()
    write_board()
    print(json.dumps(report(), indent=1))
    rb.check_and_export(PROJ, LAYERS)


if __name__ == "__main__":
    main()
