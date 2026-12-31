"""Tests for lib.py. Run: freecadcmd test_lib.py. Files go to a temporary folder."""
import math
import os
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402
import params as P  # noqa: E402


def near(a, b, tol=1e-3):
    assert abs(a - b) <= tol, f"{a} is not {b}"


def volume_matches_flat(shape, flat):
    """The fold differs from flat area x t only in the bends, by a known amount."""
    t, r, k = flat["t"], flat["r_in"], flat["k"]
    extra = sum(math.dist(b["p0"], b["p1"]) * math.pi / 2 * (0.5 - k) * t * t for b in flat["bends"])
    near(shape.Volume, flat["face"].Area * t + extra, 0.01)


def box_of(shape):
    b = shape.BoundBox
    return b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax


def test_channel():
    s = L.Sheet("crs_16ga", -50, 50, 0, 200, "channel")
    s.hole(0, 100, 5)
    s.flange("E", 25).hole(30, 15, 4.5)     # u is the parent's v, so this hole is at y=30
    s.flange("W", 25, up=False)
    shape, flat = s.build()
    assert shape.isValid() and len(shape.Solids) == 1
    for got, want in zip(box_of(shape), (-50, 50, 0, 200, P.T - 25, 25)):
        near(got, want)
    deduction = 2 * (s.setback) - s.allowance
    near(flat["size"][0], 100 + 25 + 25 - 2 * deduction)
    near(flat["size"][1], 200)
    volume_matches_flat(shape, flat)
    probe = L.cyl("x", (30, 15), 4.4, (45, 55))
    near(shape.common(probe).Volume, 0)
    assert shape.common(L.cyl("x", (170, 15), 4.4, (45, 55))).Volume > 1, "the hole is mirrored"
    assert [b["up"] for b in flat["bends"]] == [True, False]


def test_bend_deduction():
    """SendCutSend publishes a 0.108 inch deduction for 0.059 inch steel with a 0.063 inch radius."""
    t, r = 0.059, 0.063
    near(2 * (t + r) - math.pi / 2 * (r + 0.4 * t), 0.108, 0.001)


def test_tray():
    """Four flanges, open corners, a return flange, a partial flange and an odd-shaped cut."""
    s = L.Sheet("crs_16ga", -60, 60, -40, 40, "tray")
    n = s.flange("N", 40)
    lip = n.flange("N", 15)
    lip.hole(20, 9, 3.4)
    s.flange("S", 40).rect(-30, 25, 12, 8, 1)
    s.flange("E", 20, span=(-10, 25)).hole(0, 14, 3)
    s.flange("W", 20)
    s.root.poly([(-10, -10), (10, -10), (0, 10)])
    # The tray stands on the XZ plane here: u is +X, v is +Z, so n is -Y.
    shape, flat = s.build(origin=(5, 100, 50), u=(1, 0, 0), v=(0, 0, 1))
    assert shape.isValid() and len(shape.Solids) == 1
    for got, want in zip(box_of(shape), (-55, 65, 60, 100, 10, 90)):
        near(got, want)
    volume_matches_flat(shape, flat)
    assert len(flat["bends"]) == 5
    near(shape.common(L.cyl("y", (25, 90 - 9), 3.3, (55, 65))).Volume, 0)
    near(shape.common(L.box(-31 + 5 - 5, -29 + 5 + 5, 72, 78, 9, 12)).Volume, 0)      # the S flange window
    return shape, flat


def test_deep_tray():
    """A large tray with walls across its full width, holes in a wall and nuts in the sides."""
    x, y0, y1, z0, h = 200.0, 15.0, 440.0, -80.0, 60.0
    s = L.Sheet("crs_16ga", -x, x, y0, y1, "tray")
    s.flange("S", h, span=(-x, x))
    rear = s.flange("N", h, span=(-x, x))
    rear.hole(150.0, 32.0, 22.2)
    rear.rect(-60.0, 32.0, 40.0, 14.0, 2.0)
    for edge in "EW":
        side = s.flange(edge, 30.0)
        for y in (80.0, 380.0):
            side.hole(y, 18.0, P.M4_PEM)
    shape, flat = s.build(origin=(0, 0, z0))
    assert shape.isValid() and len(shape.Solids) == 1 and not flat["warnings"], flat["warnings"]
    for got, want in zip(box_of(shape), (-x, x, y0, y1, z0, z0 + h)):
        near(got, want)
    volume_matches_flat(shape, flat)
    near(shape.common(L.cyl("y", (150.0, z0 + 32.0), 22.1, (y1 - 5, y1 + 5))).Volume, 0)


def test_two_flanges_on_one_edge():
    s = L.Sheet("crs_16ga", 0, 100, 0, 50, "two")
    s.flange("N", 20, span=(5, 40))
    s.flange("N", 20, span=(60, 95), up=False)
    s.hole(50, 45, 5)
    shape, flat = s.build()
    assert shape.isValid() and len(shape.Solids) == 1 and len(flat["bends"]) == 2 and not flat["warnings"], flat["warnings"]
    volume_matches_flat(shape, flat)
    try:
        s.flange("N", 20)
    except ValueError:
        pass
    else:
        raise AssertionError("a flange across the full edge was accepted")


def test_front_panel():
    """The front panel's fold and orientation, as SPEC.md gives it."""
    s = L.Sheet("crs_16ga_cream", P.PANEL_X0, P.PANEL_X1, P.PANEL_Z0, P.PANEL_Z1, "front_panel")
    span = (P.PANEL_X0 + P.PANEL_FLANGE_END, P.PANEL_X1 - P.PANEL_FLANGE_END)
    for edge in "NS":
        s.flange(edge, P.PANEL_FLANGE, span=span, up=False)
    s.rect(P.VFD_X, P.VFD_Z, *P.WINDOW_CUT)
    for x, z in P.PANEL_SCREWS:
        s.hole(x, z, P.M3_CLEAR)
    s.hole(P.ESTOP_X, P.ESTOP_Z, P.ESTOP_HOLE_D)
    shape, flat = s.build(origin=(0, P.PANEL_Y1, 0), u=(1, 0, 0), v=(0, 0, 1))
    assert shape.isValid() and not flat["warnings"], flat["warnings"]
    for got, want in zip(box_of(shape), (P.PANEL_X0, P.PANEL_X1, 0, P.PANEL_FLANGE, P.PANEL_Z0, P.PANEL_Z1)):
        near(got, want)
    volume_matches_flat(shape, flat)


def test_guards():
    s = L.Sheet("crs_16ga", 0, 50, 0, 50, "guard")
    s.flange("N", 20)
    s.hole(25, 49, 5)
    try:
        s.build()
    except ValueError:
        pass
    else:
        raise AssertionError("a hole in a bend was accepted")
    s = L.Sheet("crs_16ga", 0, 50, 0, 50, "guard2")
    s.flange("N", 20)
    s.hole(25, 40, 5)
    assert s.build()[1]["warnings"], "a hole near a bend gave no warning"


def test_dxf():
    shape, flat = test_tray()
    path = os.path.join(tempfile.mkdtemp(), "tray.dxf")
    L.write_dxf(flat, path)
    items = L.read_dxf(path)
    cut = [e for e in items if e["layer"] == "CUT"]
    near(sum(e["layer"].startswith("BEND") for e in items), 5)
    near(sum(e["type"] == "CIRCLE" for e in cut), 2)
    near(sum(e["type"] == "ARC" for e in cut), 4)
    ends = []
    for e in cut:
        if e["type"] == "LINE":
            ends += [(e[10], e[20]), (e[11], e[21])]
        elif e["type"] == "ARC":
            ends += [(e[10] + e[40] * math.cos(math.radians(e[a])), e[20] + e[40] * math.sin(math.radians(e[a])))
                     for a in (50, 51)]
    for p in ends:                          # closed loops: each end meets exactly one other end
        assert sum(math.dist(p, q) < 1e-3 for q in ends) == 2, f"open contour at {p}"
    xs, ys = zip(*ends)
    near(max(xs) - min(xs), flat["size"][0])
    near(max(ys) - min(ys), flat["size"][1])
    length = sum(math.dist((e[10], e[20]), (e[11], e[21])) for e in cut if e["type"] == "LINE")
    length += sum(2 * math.pi * e[40] for e in cut if e["type"] == "CIRCLE")
    length += sum(math.radians((e[51] - e[50]) % 360) * e[40] for e in cut if e["type"] == "ARC")
    near(length, sum(e.Length for e in flat["face"].Edges), 0.01)


def test_solids():
    near(L.rrect("y", (10, 20), 30, 10, 2, (0, 5)).Volume, (300 - (4 - math.pi) * 4) * 5, 0.01)
    near(L.slot("x", (0, 0), 4, 20, (0, 1)).Volume, 16 * 4 + math.pi * 4, 0.01)
    b = L.cyl("x", (3, 7), 2, (0, 10)).BoundBox
    near(b.Center.y, 3), near(b.Center.z, 7)
    tube = L.tube_path([(0, 0, 0), (0, 0, 50), (30, 0, 50)], 4)
    assert tube.isValid() and tube.Volume > 0 and len(tube.Solids) == 1
    ink = L.text("NUFLOW", P.FONT, 6.5, 10, 40, 0, width=48)
    b = ink.optimalBoundingBox()
    near(b.XMin, 10, 0.05), near(b.XLength, 48, 0.05)
    assert 6.4 < b.ZLength < 7.3 and 39.5 < b.ZMin < 40.1, f"text box {b}"
    near(b.YLength, P.INK_T, 1e-3), near(b.YMax, 0, 1e-3)
    assert L.text("REFLOW", P.FONT, 3, 0, 0, 0).isValid()       # E, F and R have overlapping strokes
    logo = L.artwork(P.LOGO_JSON, P.LOGO_H, P.LOGO_X, P.LOGO_Z, 0)
    b = logo.BoundBox
    near(b.ZLength, 25.0, 0.01), near(b.XLength, P.LOGO_W, 0.01), near(b.Center.x, P.LOGO_X, 0.01)
    assert logo.isValid() and logo.Volume > 0


def test_interface():
    s = L.Sheet("ss304_16ga", 0, 60, 0, 40)
    s.flange("N", 20)
    a = L.sheet_part("a", "test", s, (0, 0, 0), (1, 0, 0), (0, 1, 0))
    b = L.part("b", "test", L.box(10, 20, 10, 20, 0, 5), "plastic_black", "bought")
    assert L.check_parts([a, b]) == []
    assert [o[:2] for o in L.overlaps([a, b])] == [("a", "b")]
    assert L.overlaps([a, b], ignore=[("b", "a")]) == []
    out = tempfile.mkdtemp()
    rows = L.export_parts([a, b], "test", out)
    assert rows[0]["bends"] == 1
    for sub in ("step/a.step", "stl/a.stl", "dxf/a.dxf", "stl/b.stl", "manifest.json"):
        assert os.path.getsize(os.path.join(out, sub)) > 100, sub


failed = 0
for name, test in [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]:
    try:
        test()
        print("PASS", name)
    except Exception:
        failed += 1
        print("FAIL", name)
        traceback.print_exc()
print("failed:", failed)
sys.stdout.flush()
os._exit(1 if failed else 0)
