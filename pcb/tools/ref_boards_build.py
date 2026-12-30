#!/usr/bin/env python3
"""Build the 2, 4 and 6 layer Nuflow reference boards.

Run this script with the Python that ships inside KiCad 10. It has no GUI.

    ref_boards_build.py            write all three projects, then check and export them
    ref_boards_build.py --no-export   write the projects only

The script overwrites every generated file in pcb/ref_2l, pcb/ref_4l and pcb/ref_6l.
It also writes its own footprints and symbols in pcb/lib.
All dimensions are in millimeters. The board origin is the top left corner.
"""

import json
import math
import re
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

import pcbnew

PCB_DIR = Path(__file__).resolve().parent.parent
FP_LIB = PCB_DIR / "lib" / "nuflow.pretty"
SYM_LIB = PCB_DIR / "lib" / "nuflow_ref.kicad_sym"
KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

# Board geometry, relative to the top left corner of the board.
SIZE = 30.0
CORNER_R = 2.0
PULLBACK = 0.5           # copper to board edge
ORIGIN = (100.0, 80.0)   # board corner on the drawing sheet
M3_INSET = 4.0
M3_KEEPOUT_R = 5.0
CLAMP = (18.0, 15.0)
LANDING_D = 6.5
CLAMP_DRILL = 2.4
BEAD_OFFSET = 1.8        # bead center, left of the screw center
LACE = [(2.5, 12.8), (2.5, 17.2)]
WEAVE = [(6.0, 15.0), (11.0, 15.0)]
VIA_D, VIA_DRILL = 0.6, 0.3

# Copper is removed from this outline on every layer. It surrounds the lacing and
# weave holes with at least 1 mm of bare laminate.
CORRIDOR = [(-1, 11.0), (4.5, 11.0), (4.5, 12.5), (12.8, 12.5), (13.5, 13.2),
            (13.5, 16.8), (12.8, 17.5), (4.5, 17.5), (4.5, 19.0), (-1, 19.0)]

MASK_T = 0.0152
OUTER_2L, OUTER, INNER = 0.0356, 0.0432, 0.0175

# Each entry lists copper thickness and dielectric (type, thickness, material, dk, df)
# from the OSH Park service pages. OSH Park gives no loss figure for the 2 and 4 layer
# dielectrics, so those use typical values. They have no effect on this design.
FR408 = "FR408HR"
BOARDS = {
    2: dict(copper=[OUTER_2L] * 2, price=5, rule=0.1524, ring=0.127, drill=0.254,
            diel=[("core", 1.524, "KB6167F", 4.5, 0.02)]),
    4: dict(copper=[OUTER, INNER, INNER, OUTER], price=10, rule=0.127, ring=0.1016,
            drill=0.254,
            diel=[("prepreg", 0.1999, FR408, 3.61, 0.01),
                  ("core", 0.9906, FR408, 3.61, 0.01),
                  ("prepreg", 0.1999, FR408, 3.61, 0.01)]),
    6: dict(copper=[OUTER, INNER, INNER, INNER, INNER, OUTER], price=15, rule=0.127,
            ring=0.1016, drill=0.2032,
            diel=[("prepreg", 0.1107, FR408, 3.23, 0.011),
                  ("core", 0.1016, FR408, 3.66, 0.009),
                  ("core", 0.9256, FR408, 3.66, 0.009),
                  ("core", 0.1016, FR408, 3.66, 0.009),
                  ("prepreg", 0.1107, FR408, 3.23, 0.011)]),
}

# Handbook values near room temperature, in J/(cm3 K).
CV_FR4 = 1.85 * 1.0
CV_COPPER = 8.96 * 0.385


def uid(*parts):
    """Return a stable UUID so that a rebuild keeps schematic links."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "nuflow/ref/" + "/".join(map(str, parts))))


# ---------------------------------------------------------------- footprints

def fp_text(kind, name, value, y, layer, hide=False):
    head = f'(property "{name}" "{value}"' if kind == "property" else f'(fp_text user "{value}"'
    return (f'  {head} (at 0 {y} 0) (layer "{layer}")'
            f'{" (hide yes)" if hide else ""}'
            f' (effects (font (size 0.8 0.8) (thickness 0.15))))\n')


def fp_circle(r, layer, width=0.1, x=0.0):
    return (f'  (fp_circle (center {x} 0) (end {x + r} 0)'
            f' (stroke (width {width}) (type solid)) (fill no) (layer "{layer}"))\n')


def footprint(name, descr, body, courtyard_r):
    return (f'(footprint "{name}"\n  (version 20260206)\n  (generator "nuflow_ref_boards")\n'
            f'  (layer "F.Cu")\n  (descr "{descr}")\n'
            + fp_text("property", "Reference", "REF**", -courtyard_r - 0.8, "F.Fab")
            + fp_text("property", "Value", name, courtyard_r + 0.8, "F.Fab", hide=True)
            + fp_text("property", "Datasheet", "", 0, "F.Fab", hide=True)
            + fp_text("property", "Description", "", 0, "F.Fab", hide=True)
            + '  (attr exclude_from_pos_files exclude_from_bom)\n'
            + fp_circle(courtyard_r, "F.CrtYd", 0.05) + fp_circle(courtyard_r, "B.CrtYd", 0.05)
            + body + '  (embedded_fonts no)\n)\n')


def npth(d):
    return (f'  (pad "" np_thru_hole circle (at 0 0) (size {d} {d}) (drill {d})'
            f' (layers "*.Cu" "*.Mask"))\n')


def keepout(r):
    r /= math.cos(math.pi / 72)  # keeps the flat sides of the polygon at the full radius
    pts = " ".join(f"(xy {r * math.cos(2 * math.pi * i / 72):.4f}"
                   f" {r * math.sin(2 * math.pi * i / 72):.4f})" for i in range(72))
    return ('  (zone (net 0) (net_name "") (layers "*.Cu") (name "no copper")'
            ' (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25)'
            ' (keepout (tracks not_allowed) (vias not_allowed) (pads allowed)'
            ' (copperpour not_allowed) (footprints allowed))'
            f' (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pts})))\n')


def write_footprints():
    FP_LIB.mkdir(parents=True, exist_ok=True)
    fps = {
        "RefBoard_Standoff_M3": footprint(
            "RefBoard_Standoff_M3",
            "3.2 mm unplated M3 hole with a 5 mm radius copper keepout on every layer",
            npth(3.2) + keepout(M3_KEEPOUT_R) + fp_circle(3.5, "F.Fab"), 3.6),
        "RefBoard_Weave_3mm": footprint(
            "RefBoard_Weave_3mm",
            "3 mm unplated hole for a glass braid thermocouple cable", npth(3.0), 1.6),
        "RefBoard_Lace_1.5mm": footprint(
            "RefBoard_Lace_1.5mm", "1.5 mm unplated hole for a stainless wire tie",
            npth(1.5), 0.85),
        "RefBoard_BeadClamp_M2": footprint(
            "RefBoard_BeadClamp_M2",
            "Plated M2 clearance hole with bare copper landings for a 5 mm washer."
            " No solder paste.",
            f'  (pad "1" thru_hole circle (at 0 0) (size {LANDING_D} {LANDING_D})'
            f' (drill {CLAMP_DRILL}) (layers "*.Cu" "*.Mask")'
            ' (remove_unused_layers no) (zone_connect 2))\n'
            + fp_circle(2.5, "F.Fab") + fp_circle(0.5, "F.Fab", x=-BEAD_OFFSET),
            LANDING_D / 2 + 0.15),
    }
    for name, text in fps.items():
        (FP_LIB / f"{name}.kicad_mod").write_text(text)


# ----------------------------------------------------------------- schematic

def effects(size=1.27, justify="", hide=False):
    j = f" (justify {justify})" if justify else ""
    return f'(effects (font (size {size} {size})){j}{" (hide yes)" if hide else ""})'


def prop(name, value, x, y, hide=False, justify=""):
    return (f'(property "{name}" "{value}" (at {x:g} {y:g} 0)'
            f'{" (hide yes)" if hide else ""} {effects(justify=justify)})\n')


def symbol_def(name, ref, graphics, pin="", power="", prefix=""):
    base = name
    return (f'(symbol "{prefix}{name}" {power}(pin_numbers (hide yes)) (pin_names (offset 0)'
            f' (hide yes)) (exclude_from_sim no) (in_bom no) (on_board yes)\n'
            + prop("Reference", ref, 0, 5.08, hide=ref.startswith("#"))
            + prop("Value", name, 0, -5.08)
            + prop("Footprint", "", 0, 0, True) + prop("Datasheet", "", 0, 0, True)
            + prop("Description", "", 0, 0, True)
            + f'(symbol "{base}_0_1" {graphics})\n(symbol "{base}_1_1" {pin})\n'
            '(embedded_fonts no))\n')


def circ(r, fill="none", x=0.0):
    return (f'(circle (center {x} 0) (radius {r}) (stroke (width 0.254) (type default))'
            f' (fill (type {fill})))')


def line(*pts):
    return ('(polyline (pts ' + " ".join(f"(xy {x} {y})" for x, y in pts)
            + ') (stroke (width 0.254) (type default)) (fill (type none)))')


def pin(kind, y, angle, length):
    return (f'(pin {kind} line (at 0 {y} {angle}) (length {length})'
            f' (name "THERMAL" {effects()}) (number "1" {effects()}))')


def symbol_defs(prefix=""):
    cross = line((-2.54, 0), (2.54, 0)) + line((0, -2.54), (0, 2.54))
    return "".join([
        symbol_def("UnplatedHole", "H", circ(1.27) + cross, prefix=prefix),
        symbol_def("BeadClamp", "TC", circ(3.048, "background") + circ(1.016)
                   + circ(0.508, "outline", -2.032),
                   pin("passive", -5.08, 90, 2.032), prefix=prefix),
        symbol_def("THERMAL", "#PWR", line((0, 0), (0, -1.27), (-1.27, -1.27),
                                                (-1.27, -2.54), (1.27, -2.54),
                                                (1.27, -1.27), (0, -1.27)),
                   pin("power_in", 0, 270, 0), power="(power global) ", prefix=prefix),
        symbol_def("CopperDriven", "#FLG", line((0, 0), (0, 1.27), (-1.016, 1.905),
                                               (0, 2.54), (1.016, 1.905), (0, 1.27)),
                   pin("power_out", 0, 90, 0), power="(power global) ", prefix=prefix),
    ])


def write_symbols():
    SYM_LIB.write_text('(kicad_symbol_lib (version 20251024) (generator "nuflow_ref_boards")'
                       ' (generator_version "10.0")\n' + symbol_defs() + ')\n')


def parts():
    """Return every footprint as (ref, symbol, value, footprint, board xy, sheet xy)."""
    far = SIZE - M3_INSET
    corners = [(M3_INSET, M3_INSET), (far, M3_INSET), (M3_INSET, far), (far, far)]
    out = []
    for i, xy in enumerate(corners):
        out.append((f"H{i + 1}", "UnplatedHole", "M3 standoff", "RefBoard_Standoff_M3",
                    xy, (45.72 + 25.4 * i, 53.34)))
    for i, xy in enumerate(LACE):
        out.append((f"H{i + 5}", "UnplatedHole", "Lace 1.5 mm", "RefBoard_Lace_1.5mm",
                    xy, (45.72 + 25.4 * i, 91.44)))
    for i, xy in enumerate(WEAVE):
        out.append((f"H{i + 7}", "UnplatedHole", "Weave 3 mm", "RefBoard_Weave_3mm",
                    xy, (96.52 + 25.4 * i, 91.44)))
    out.append(("TC1", "BeadClamp", "Type K bead clamp", "RefBoard_BeadClamp_M2",
                CLAMP, (180.34, 53.34)))
    return out


def sch_symbol(proj, root, ref, sym, value, fp, x, y, val_dy=5.08, ref_dy=-5.08):
    power = ref.startswith("#")
    pins = "" if sym == "UnplatedHole" else f'(pin "1" (uuid "{uid(proj, ref, "pin")}"))\n'
    return (f'(symbol (lib_id "nuflow_ref:{sym}") (at {x:g} {y:g} 0) (unit 1)'
            f' (exclude_from_sim no) (in_bom no) (on_board yes) (dnp no)'
            f' (uuid "{uid(proj, ref)}")\n'
            + prop("Reference", ref, x, y + ref_dy, hide=power)
            + prop("Value", value, x, y + val_dy)
            + prop("Footprint", f"nuflow:{fp}" if fp else "", x, y, True)
            + prop("Datasheet", "", x, y, True) + prop("Description", "", x, y, True)
            + pins + f'(instances (project "{proj}" (path "/{root}"'
            f' (reference "{ref}") (unit 1)))))\n')


def write_schematic(proj, layers):
    root = uid(proj, "root")

    def text(s, x, y, size=1.27):
        s = s.replace("\n", "\\n")
        return (f'(text "{s}" (exclude_from_sim no) (at {x:g} {y:g} 0)'
                f' {effects(size, "left top")} (uuid "{uid(proj, "text", x, y)}"))\n')

    def wire(x1, y1, x2, y2):
        return (f'(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g}))'
                ' (stroke (width 0) (type default))'
                f' (uuid "{uid(proj, "wire", x1, y1, x2, y2)}"))\n')

    body = ""
    for ref, sym, value, fp, _, (x, y) in parts():
        dy = 8.89 if sym == "BeadClamp" else 5.08
        if sym == "BeadClamp":
            # The value sits beside the symbol because the wire leaves from below.
            body += sch_symbol(proj, root, ref, sym, value, fp, x, y, val_dy=-7.62,
                               ref_dy=-5.08)
        else:
            body += sch_symbol(proj, root, ref, sym, value, fp, x, y, val_dy=dy)
    cx, cy = 180.34, 53.34
    body += wire(cx, cy + 5.08, cx, cy + 10.16) + wire(cx, cy + 10.16, cx, cy + 15.24)
    body += wire(cx, cy + 10.16, cx + 20.32, cy + 10.16)
    body += (f'(junction (at {cx:g} {cy + 10.16:g}) (diameter 0) (color 0 0 0 0)'
             f' (uuid "{uid(proj, "junction")}"))\n')
    body += sch_symbol(proj, root, "#PWR01", "THERMAL", "THERMAL", "", cx, cy + 15.24,
                       val_dy=5.08)
    body += sch_symbol(proj, root, "#FLG01", "CopperDriven", "CopperDriven", "",
                       cx + 20.32, cy + 10.16, val_dy=-5.08)
    body += text("Standoff holes, unplated. All copper is 5 mm or more from the center.",
                 30.48, 38.1, 1.5)
    body += text("Cable strain relief, unplated. No copper within 1 mm.", 30.48, 76.2, 1.5)
    body += text("Bead clamp and board copper", 160.02, 38.1, 1.5)
    body += text(
        f"All {layers} copper layers are one THERMAL pour.\nTHERMAL is not ground."
        " Keep it off the chassis.\nCopperDriven only satisfies the electrical check.",
        160.02, 81.28)
    body += text(
        "ASSEMBLY\n"
        "1. Lay the cable on the top side, from the board edge to H7.\n"
        "2. Pass the bead end down through H7 and up through H8.\n"
        "3. Clamp the bead on the bare copper under a 5 mm washer with an M2 stainless screw.\n"
        "4. Tie the cable down with stainless wire through H5 and H6.\n"
        "5. Do not use solder. It melts in use.",
        30.48, 114.3, 1.5)
    (PCB_DIR / proj / f"{proj}.kicad_sch").write_text(
        f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")\n'
        f'(uuid "{root}") (paper "A4")\n'
        f'(title_block (title "Nuflow reference board, {layers} layers") (rev "A")'
        ' (comment 1 "Holds one type K bead inside the reflow oven"))\n'
        f'(lib_symbols {symbol_defs("nuflow_ref:")})\n{body}'
        '(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')


# ------------------------------------------------------------------- project

def write_project(proj, layers):
    d = PCB_DIR / proj
    d.mkdir(parents=True, exist_ok=True)
    b = BOARDS[layers]
    (d / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "nuflow") (type "KiCad")'
        ' (uri "${KIPRJMOD}/../lib/nuflow.pretty") (options "")'
        ' (descr "Nuflow footprints"))\n)\n')
    (d / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "nuflow_ref") (type "KiCad")'
        ' (uri "${KIPRJMOD}/../lib/nuflow_ref.kicad_sym") (options "")'
        ' (descr "Nuflow reference board symbols"))\n)\n')
    rules = {
        "min_clearance": b["rule"], "min_track_width": b["rule"],
        "min_connection": b["rule"], "min_via_annular_width": b["ring"],
        "min_via_diameter": round(b["drill"] + 2 * b["ring"], 4),
        "min_through_hole_diameter": b["drill"], "min_copper_edge_clearance": 0.381,
        "min_hole_clearance": 0.254, "min_hole_to_hole": 0.254,
        "min_silk_clearance": 0.1, "min_text_height": 0.8, "min_text_thickness": 0.15,
        "solder_mask_to_copper_clearance": 0.0,
    }
    pro = {
        "board": {"design_settings": {
            "rules": rules, "drc_exclusions": [], "meta": {"version": 2},
            "track_widths": [0.0], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}]}},
        "erc": {"erc_exclusions": [], "meta": {"version": 0}},
        "meta": {"filename": f"{proj}.kicad_pro", "version": 3},
        "net_settings": {"classes": [{
            "name": "Default", "clearance": 0.2, "track_width": 0.25,
            "via_diameter": VIA_D, "via_drill": VIA_DRILL, "bus_width": 12,
            "wire_width": 6, "line_style": 0, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2, "priority": 2147483647}], "meta": {"version": 5}},
        "sheets": [[uid(proj, "root"), "Root"]], "text_variables": {},
    }
    (d / f"{proj}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n")


# --------------------------------------------------------------------- board

def pt(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def rounded_rect(inset, r):
    """Return the points of a rounded square, inset from the board edge."""
    lo, hi, pts = inset + r, SIZE - inset - r, []
    for cx, cy, start in [(hi, lo, -90), (hi, hi, 0), (lo, hi, 90), (lo, lo, 180)]:
        for i in range(13):
            a = math.radians(start + 7.5 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def add_edge(board):
    r, s = CORNER_R, SIZE
    k = r * (1 - math.sqrt(0.5))
    for a, b in [((r, 0), (s - r, 0)), ((s, r), (s, s - r)),
                 ((s - r, s), (r, s)), ((0, s - r), (0, r))]:
        seg = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pt(*a)), seg.SetEnd(pt(*b))
        seg.SetLayer(pcbnew.Edge_Cuts), seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)
    for a, m, b in [((s - r, 0), (s - k, k), (s, r)), ((s, s - r), (s - k, s - k), (s - r, s)),
                    ((r, s), (k, s - k), (0, s - r)), ((0, r), (k, k), (r, 0))]:
        arc = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        arc.SetArcGeometry(pt(*a), pt(*m), pt(*b))
        arc.SetLayer(pcbnew.Edge_Cuts), arc.SetWidth(pcbnew.FromMM(0.1))
        board.Add(arc)


def add_text(board, s, x, y, h, layer=pcbnew.F_SilkS, thickness=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s), t.SetPosition(pt(x, y)), t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h)))
    t.SetTextThickness(pcbnew.FromMM(thickness or max(0.15, h * 0.15)))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    board.Add(t)


def add_line(board, a, b, layer=pcbnew.F_SilkS):
    seg = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(pt(*a)), seg.SetEnd(pt(*b))
    seg.SetLayer(layer), seg.SetWidth(pcbnew.FromMM(0.2))
    board.Add(seg)


def add_arrow(board, x1, x2, y, head=0.7, layer=pcbnew.F_SilkS):
    for a, b in [((x1, y), (x2, y)), ((x2 - head, y - head), (x2, y)),
                 ((x2 - head, y + head), (x2, y))]:
        add_line(board, a, b, layer)


def dist_to_polygon(p, poly):
    """Return the distance from a point to the nearest polygon edge."""
    best = 1e9
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
    return best


def inside(p, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


# Silkscreen areas that stay free of vias, as x1, y1, x2, y2.
TEXT_AREAS = [(9.2, 1.6, 20.8, 7.2), (9.2, 19.6, 20.8, 28.4), (14.2, 8.2, 18.2, 10.6),
              (15.4, 10.0, 17.0, 12.0), (12.5, 14.0, 14.8, 16.0), (0.8, 9.0, 6.2, 10.9)]


def via_points():
    """Return a dense ring around the landing, then a 3 mm grid over the rest."""
    def ok(p):
        far = SIZE - M3_INSET
        margin = VIA_D / 2 + 0.2
        return (all(math.hypot(p[0] - x, p[1] - y) >= M3_KEEPOUT_R + margin
                    for x in (M3_INSET, far) for y in (M3_INSET, far))
                and not inside(p, CORRIDOR) and dist_to_polygon(p, CORRIDOR) >= margin
                and min(p[0], p[1], SIZE - p[0], SIZE - p[1]) >= PULLBACK + margin
                and not any(a <= p[0] <= c and b <= p[1] <= d for a, b, c, d in TEXT_AREAS))
    ring_r = LANDING_D / 2 + 0.75
    ring = [(CLAMP[0] + ring_r * math.cos(math.radians(15 * i)),
             CLAMP[1] + ring_r * math.sin(math.radians(15 * i))) for i in range(24)]
    ring = [p for p in ring if ok(p)]
    # The grid is offset so that its rows fall outside the text areas.
    steps = [1.2 + 2.76 * i for i in range(11)]
    grid = [(x, y) for x in steps for y in steps
            if ok((x, y)) and math.hypot(x - CLAMP[0], y - CLAMP[1]) >= ring_r + 1.2]
    return ring, grid


def copper_layers(board, layers):
    return [pcbnew.F_Cu] + [board.GetLayerID(f"In{i}.Cu") for i in range(1, layers - 1)] \
        + [pcbnew.B_Cu]


def stackup_text(layers):
    b = BOARDS[layers]
    names = ["F.Cu"] + [f"In{i}.Cu" for i in range(1, layers - 1)] + ["B.Cu"]
    mask = (' (color "Purple") (thickness {t}) (material "Purple LPI") (epsilon_r 3.3)'
            ' (loss_tangent 0))').format(t=MASK_T)
    s = '(stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White"))'
    s += '(layer "F.Paste" (type "Top Solder Paste"))'
    s += '(layer "F.Mask" (type "Top Solder Mask")' + mask
    for i, name in enumerate(names):
        s += f'(layer "{name}" (type "copper") (thickness {b["copper"][i]}))'
        if i < layers - 1:
            kind, t, mat, dk, df = b["diel"][i]
            s += (f'(layer "dielectric {i + 1}" (type "{kind}") (thickness {t})'
                  f' (material "{mat}") (epsilon_r {dk}) (loss_tangent {df}))')
    s += '(layer "B.Mask" (type "Bottom Solder Mask")' + mask
    s += '(layer "B.Paste" (type "Bottom Solder Paste"))'
    s += '(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))'
    return s + '(copper_finish "ENIG") (dielectric_constraints no))'


def thickness(layers):
    b = BOARDS[layers]
    return round(sum(b["copper"]) + sum(x[1] for x in b["diel"]) + 2 * MASK_T, 4)


def write_board(proj, layers):
    path = PCB_DIR / proj / f"{proj}.kicad_pcb"
    path.unlink(missing_ok=True)
    board = pcbnew.NewBoard(str(path))
    board.SetCopperLayerCount(layers)
    board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(thickness(layers)))
    tb = board.GetTitleBlock()
    tb.SetTitle(f"Nuflow reference board, {layers} layers")
    tb.SetRevision("A")
    net = pcbnew.NETINFO_ITEM(board, "THERMAL")
    board.Add(net)
    cu = copper_layers(board, layers)
    lset = pcbnew.LSET()
    for l in cu:
        lset.AddLayer(l)

    add_edge(board)
    root = uid(proj, "root")
    for ref, _, value, fp_name, xy, _ in parts():
        fp = pcbnew.FootprintLoad(str(FP_LIB), fp_name)
        fp.SetFPID(pcbnew.LIB_ID("nuflow", fp_name))
        fp.SetReference(ref), fp.SetValue(value), fp.SetPosition(pt(*xy))
        fp.SetPath(pcbnew.KIID_PATH(f"/{uid(proj, ref)}"))
        fp.SetSheetname("/"), fp.SetSheetfile(f"{proj}.kicad_sch")
        board.Add(fp)
        for pad in fp.Pads():
            if pad.GetNumber():
                pad.SetNet(net)

    ring, grid = via_points()
    for x, y in ring + grid:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y)), v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetWidth(pcbnew.FromMM(VIA_D)), v.SetNet(net)
        board.Add(v)

    def zone(points):
        z = pcbnew.ZONE(board)
        z.SetLayerSet(lset)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(pt(x, y))
        board.Add(z)
        return z

    pour = zone(rounded_rect(PULLBACK, CORNER_R - PULLBACK))
    pour.SetNet(net), pour.SetZoneName("THERMAL")
    pour.SetLocalClearance(0), pour.SetMinThickness(pcbnew.FromMM(0.25))
    pour.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    corridor = zone(CORRIDOR)
    corridor.SetIsRuleArea(True), corridor.SetZoneName("Cable, no copper")
    corridor.SetDoNotAllowZoneFills(True), corridor.SetDoNotAllowTracks(True)
    corridor.SetDoNotAllowVias(True), corridor.SetDoNotAllowPads(False)
    corridor.SetDoNotAllowFootprints(False)

    add_text(board, "NUFLOW", 15, 3.0, 1.6)
    add_text(board, "REF", 15, 5.8, 1.6)
    add_text(board, str(layers), 15, 22.6, 4.0, thickness=0.6)
    add_text(board, "LAYERS", 15, 26.9, 1.2, thickness=0.18)
    add_text(board, "BEAD", CLAMP[0] - BEAD_OFFSET, 9.4, 1.0)
    x = CLAMP[0] - BEAD_OFFSET
    for a, b in [((x, 10.2), (x, 11.8)), ((x - 0.5, 11.3), (x, 11.8)),
                 ((x + 0.5, 11.3), (x, 11.8))]:
        add_line(board, a, b)
    add_text(board, "CABLE", 3.6, 10.0, 1.0)
    # The cable runs on top, under the board between the weave holes, then on top again.
    add_arrow(board, 0.7, 4.1, 15)
    add_arrow(board, 7.8, 9.2, 15, head=0.5, layer=pcbnew.B_SilkS)
    add_arrow(board, 12.8, 14.2, 15, head=0.5)
    add_text(board, "NUFLOW REF", 15, 3.0, 1.2, pcbnew.B_SilkS)
    add_text(board, f"{layers}L", 15, 23.6, 4.0, pcbnew.B_SilkS, thickness=0.6)
    board.Save(str(path))

    # pcbnew cannot write a stackup from Python, so insert it as text and reload.
    text = path.read_text()
    assert "(stackup" not in text and text.count("(setup") == 1
    path.write_text(text.replace("(setup", "(setup " + stackup_text(layers), 1))
    board = pcbnew.LoadBoard(str(path))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(path))
    return len(ring), len(grid)


# ------------------------------------------------------------ report, checks

def report(proj, layers):
    """Measure the saved board and return its area, price and heat capacity."""
    board = pcbnew.LoadBoard(str(PCB_DIR / proj / f"{proj}.kicad_pcb"))
    b = BOARDS[layers]
    outline = SIZE ** 2 - (4 - math.pi) * CORNER_R ** 2
    holes = sum(math.pi * (d / 2) ** 2 for d in
                [3.2] * 4 + [3.0] * 2 + [1.5] * 2 + [CLAMP_DRILL])
    vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    drilled = math.pi * (CLAMP_DRILL / 2) ** 2 + len(vias) * math.pi * (VIA_DRILL / 2) ** 2
    pour = [z for z in board.Zones() if not z.GetIsRuleArea()][0]
    areas, islands = [], []
    for l in copper_layers(board, layers):
        poly = pour.GetFilledPolysList(l)
        islands.append(poly.OutlineCount())
        areas.append(poly.Area() / 1e12 - drilled)
    laminate = (outline - holes) * sum(x[1] for x in b["diel"]) / 1000
    copper = sum(a * t for a, t in zip(areas, b["copper"])) / 1000
    fr4_j, cu_j = laminate * CV_FR4, copper * CV_COPPER
    sq_in = SIZE ** 2 / 645.16
    full = (sum(x[1] for x in b["diel"]) * CV_FR4 + sum(b["copper"]) * CV_COPPER)
    return {
        "layers": layers, "thickness_mm": thickness(layers), "vias": len(vias),
        "fill_pieces_per_layer": islands,
        "copper_area_mm2": [round(a, 1) for a in areas],
        "area_sq_in": round(sq_in, 3), "price_usd_for_3": round(sq_in * b["price"], 2),
        "fr4_J_per_K": round(fr4_j, 3), "copper_J_per_K": round(cu_j, 3),
        "total_J_per_K": round(fr4_j + cu_j, 3),
        "areal_J_per_cm2_K": round((fr4_j + cu_j) / (outline - holes) * 100, 4),
        "areal_full_copper_J_per_cm2_K": round(full / 10, 4),
        "total_copper_um": round(sum(b["copper"]) * 1000, 1),
    }


def cli(*args, check=True):
    r = subprocess.run([KICAD_CLI, *map(str, args)], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"kicad-cli {' '.join(map(str, args))}\n{r.stdout}{r.stderr}")
    return r


def revision(pcb):
    """Return the revision from the title block of a board file."""
    match = re.search(r'\(title_block\b.*?\(rev "([^"]+)"\)', pcb.read_text(), re.S)
    if not match:
        raise SystemExit(f"{pcb} has no revision in its title block.")
    return match[1]


def check_and_export(proj, layers):
    """Check the saved board and export it. The zip name includes the board revision."""
    d = PCB_DIR / proj
    sch, pcb = d / f"{proj}.kicad_sch", d / f"{proj}.kicad_pcb"
    renders, gerbers, reports = d / "renders", d / "gerbers", d / "reports"
    for folder in (renders, gerbers, reports):
        folder.mkdir(exist_ok=True)
    erc = cli("sch", "erc", "--severity-all", "--exit-code-violations",
              "-o", reports / "erc.rpt", sch, check=False)
    drc = cli("pcb", "drc", "--schematic-parity", "--severity-all", "--refill-zones",
              "--exit-code-violations", "-o", reports / "drc.rpt", pcb, check=False)
    print(proj, "ERC exit", erc.returncode, "DRC exit", drc.returncode)
    print(drc.stdout.strip())
    for side in ("top", "bottom"):
        cli("pcb", "render", "--side", side, "-w", 1200, "--height", 1200, "--zoom", 1,
            "--quality", "high", "--use-board-stackup-colors", "--background", "opaque",
            "-o", renders / f"{proj}_{side}.png", pcb)
    cli("sch", "export", "pdf", "-o", renders / f"{proj}_schematic.pdf", sch)
    names = ["F.Cu"] + [f"In{i}.Cu" for i in range(1, layers - 1)] + [
        "B.Cu", "F.Mask", "B.Mask", "F.SilkS", "B.SilkS", "Edge.Cuts"]
    for old in [*gerbers.glob("*.g*"), *gerbers.glob("*.drl")]:
        old.unlink()
    cli("pcb", "export", "gerbers", "--layers", ",".join(names), "-o", f"{gerbers}/", pcb)
    cli("pcb", "export", "drill", "--excellon-separate-th", "-o", f"{gerbers}/", pcb)
    files = sorted([*gerbers.glob("*.g*"), *gerbers.glob("*.drl")])
    with zipfile.ZipFile(gerbers / f"{proj}_rev{revision(pcb)}_oshpark.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
            f.unlink()


def main():
    write_footprints()
    write_symbols()
    for layers in BOARDS:
        proj = f"ref_{layers}l"
        write_project(proj, layers)
        write_schematic(proj, layers)
        ring, grid = write_board(proj, layers)
        print(proj, "ring vias", ring, "grid vias", grid)
        print(json.dumps(report(proj, layers)))
        if "--no-export" not in sys.argv:
            check_and_export(proj, layers)


if __name__ == "__main__":
    main()
