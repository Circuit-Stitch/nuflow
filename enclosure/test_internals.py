"""Checks for internals.py. Run: freecadcmd test_internals.py. It writes no files to build/."""
import math
import os
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Part  # noqa: E402

import internals as M  # noqa: E402
import lib as L  # noqa: E402
import params as P  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}{'  (' + str(detail) + ')' if detail != '' else ''}")
    if not ok:
        FAILS.append(name)


def limits(shape):
    b = shape.BoundBox
    return b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax


def flat_report(p):
    """Measure a flat pattern: hole to bend, hole to edge, and hole size."""
    flat, face = p["flat"], p["flat"]["face"]
    t, r = flat["t"], flat["r_in"]
    half = math.pi / 2 * (r + flat["k"] * t) / 2                # bend centerline to tangent line
    lines = [Part.makeLine((*b["p0"], 0), (*b["p1"], 0)) for b in flat["bends"]]
    inner = [w for w in face.Wires if not w.isSame(face.OuterWire)]
    to_bend = min((w.distToShape(l)[0] - half + t + r for w in inner for l in lines), default=99)
    gaps = [w.distToShape(face.OuterWire)[0] for w in inner]
    gaps += [a.distToShape(b)[0] for i, a in enumerate(inner) for b in inner[i + 1:]
             if a.BoundBox.Center.distanceToPoint(b.BoundBox.Center) < 60]
    return to_bend, min(gaps, default=99), len(inner)


def main():
    parts = M.build()
    by = {p["name"]: p for p in parts}

    bad = L.check_parts(parts)
    check("lib.check_parts", not bad, bad or "")
    bad = [p["name"] for p in parts if not p["shape"].Solids or
           not all(s.isValid() and s.isClosed() and s.Volume > 0 for s in p["shape"].Solids)]
    check("every solid is valid, closed and positive", not bad, bad or sum(len(p["shape"].Solids) for p in parts))
    # The shared overlap check looks at pairs of parts. This one looks inside each compound.
    bad = []
    for p in parts:
        ss = p["shape"].Solids
        if p["name"] == "tc_reader" or len(ss) < 2:
            continue
        for i, a in enumerate(ss):
            bad += [p["name"] for b in ss[i + 1:] if a.BoundBox.intersect(b.BoundBox) and a.common(b).Volume > 0.5]
    check("solids inside one part do not overlap", not bad, sorted(set(bad)) or "")
    bad = L.overlaps(parts, min_volume=0.05, ignore=M.OVERLAP_OK)
    check("parts do not overlap", not bad, bad or "")

    # Flat patterns, measured without the warnings in lib.py.
    tmp = tempfile.mkdtemp()
    for p in parts:
        if p["kind"] != "sheet_metal":
            continue
        to_bend, web, n = flat_report(p)
        size = sorted(p["flat"]["size"])
        path = os.path.join(tmp, p["name"] + ".dxf")
        L.write_dxf(p["flat"], path)
        cut = [e for e in L.read_dxf(path) if e["layer"] == "CUT"]
        ends = []
        for e in cut:
            if e["type"] == "LINE":
                ends += [(e[10], e[20]), (e[11], e[21])]
            elif e["type"] == "ARC":
                ends += [(e[10] + e[40] * math.cos(math.radians(e[k])), e[20] + e[40] * math.sin(math.radians(e[k])))
                         for k in (50, 51)]
        closed = all(sum(math.dist(a, b) < 1e-3 for b in ends) == 2 for a in ends)
        ok = to_bend >= P.CUTOUT_TO_BEND - 1e-3 and web >= 1.5 and closed and size[0] < 762 and size[1] < 1117
        check(f"flat {p['name']}", ok, f"{size[1]:.1f} x {size[0]:.1f}, {len(p['flat']['bends'])} bends, {n} cuts, "
              f"to bend {'-' if to_bend > 98 else round(to_bend, 2)}, thinnest web {'-' if web > 98 else round(web, 2)}")

    # Positions that other modules and the renderer use.
    for name, want in P.BAY_ITEMS.items():
        got, lim = limits(by[name]["shape"]), M.item_box(name)
        slack = 0.6 if name == "tc_reader" else 0.05            # its sockets overhang by 0.5
        ok = all(g >= w - slack if i % 2 == 0 else g <= w + slack for i, (g, w) in enumerate(zip(got, lim)))
        check(f"{name} stays in its space", ok, "" if ok else [round(g - w, 2) for g, w in zip(got, lim)])
    b = limits(by["sample_board"]["shape"])
    check("board size and height", abs(b[1] - b[0] - P.SHOW["size"][0]) < 0.05 and abs(b[3] - b[2] - P.SHOW["size"][1]) < 0.05
          and abs(b[4] - P.BOARD_Z0) < 1e-3, [round(v, 2) for v in b])
    check("board is one solid with parts on top", len(by["sample_board"]["shape"].Solids) == 1 and b[5] > P.BOARD_Z0 + P.SHOW["size"][2] + 1)
    check("board is centered", abs(b[0] + b[1]) < 0.1 and abs((b[2] + b[3]) / 2 - P.BOARD_YC) < 0.1)
    check("rail screw heads leave 15 under the board",
          P.BOARD_Z0 - P.CROSSBAR_TOP - P.SS_T - P.M4_HEAD_H >= P.BOARD_CLEAR_BELOW)

    def gap(a, b):
        return by[a]["shape"].distToShape(by[b]["shape"])[0]
    ledge = [by[f"board_rail_{s}"]["shape"].common(L.box(*b[:4], b[4] - 1, b[4])).Volume for s in ("left", "right")]
    check("both ledges are under the board", min(ledge) > 3 * P.SHOW["size"][1], [round(v / P.SHOW["size"][1], 2) for v in ledge])
    ring = [Part.makeTorus(P.ELEMENT_D / 2, P.ELEMENT_WIRE_D / 2, Part.Vertex(P.FAN_X, y, P.FAN_Z).Point,
                           L.V(0, 1, 0)) for y in P.ELEMENT_YS]
    for n in ("high_limit_bulb", "high_limit_capillary", "baffle_standoffs"):
        d = min(by[n]["shape"].distToShape(r)[0] for r in ring)
        check(f"{n} does not touch the element", d > 3.0, round(d, 1))
    for n in ("air_thermocouple", "check_thermocouple"):
        bead = max(by[n]["shape"].Solids, key=lambda s: s.BoundBox.XMax)
        d = min(bead.distToShape(by[o]["shape"])[0] for o in ("board_rail_left", "thermocouple_clip", "crossbar_front", "crossbar_rear",
                                                              "sample_board", "baffle", "rail_screws"))
        check(f"{n} bead touches no metal", d > 2.0, round(d, 1))
    d = gap("door_switch_metal", "door_striker")
    check("plungers touch the striker", d < 1e-3, round(d, 4))
    check("switch terminals clear the cover and bracket",
          min(gap("door_switch_metal", "door_switch_cover"), gap("door_switch_mains", "door_switch_cover")) >= 2.0,
          round(min(gap("door_switch_metal", "door_switch_cover"), gap("door_switch_mains", "door_switch_cover")), 1))
    check("thermocouple reader is away from the boost converter", gap("tc_reader", "boost_converter") > 60,
          round(gap("tc_reader", "boost_converter"), 1))
    lv = [n for n, i in P.BAY_ITEMS.items() if i["zone"] == "lv"]
    check("low-voltage boards are left of the divider", all(limits(by[n]["shape"])[1] <= P.DIVIDER_X + 1e-6 for n in lv))
    pts = M.capillary_path()
    n = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
    check("capillary is long enough", n < P.CAPILLARY[1] - 50, f"route {n:.0f} of {P.CAPILLARY[1]:.0f}")
    print(f"{len(parts)} parts, {len(FAILS)} failures")
    return bool(FAILS)


try:
    code = main()
except Exception:
    traceback.print_exc()
    code = 2
sys.stdout.flush()
os._exit(code)
