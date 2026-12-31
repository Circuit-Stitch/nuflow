"""Checks for front_panel.py. Run: freecadcmd test_front_panel.py. Files go to artwork/ only."""
import math
import os
import sys
import tempfile
import traceback
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_panel as F  # noqa: E402
import lib as L  # noqa: E402
import params as P  # noqa: E402
import Part  # noqa: E402

PEM_HOLES = (P.M3_PEM, P.VFD_STUD_HOLE_D, F.GROUND_STUD_HOLE_D)


def test_solids(parts):
    for p in parts:
        assert p["shape"].Solids, p["name"]
        for s in p["shape"].Solids:
            assert s.isValid() and s.isClosed() and s.Volume > 0, f"{p['name']} volume {s.Volume}"


def test_shared_checks(parts):
    assert L.check_parts(parts) == [], L.check_parts(parts)
    found = L.overlaps(parts, min_volume=0.01)
    assert not found, found


def segment_gap(point, bend):
    (x, y), (x0, y0), (x1, y1) = point, bend["p0"], bend["p1"]
    dx, dy = x1 - x0, y1 - y0
    f = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
    return math.dist(point, (x0 + f * dx, y0 + f * dy))


def test_flat_patterns(parts):
    """Compare each hole with the bend and edge limits, in the flat pattern."""
    for p in (p for p in parts if p["kind"] == "sheet_metal"):
        flat, name = p["flat"], p["name"]
        t, r, k = flat["t"], flat["r_in"], flat["k"]
        extra = sum(math.dist(b["p0"], b["p1"]) * math.pi / 2 * (0.5 - k) * t * t for b in flat["bends"])
        assert abs(p["shape"].Volume + flat.get("machined_volume", 0.0) - flat["face"].Area * t - extra) < 0.05, f"{name}: fold and flat differ"
        assert flat["size"][0] < 44 * 25.4 and flat["size"][1] < 30 * 25.4, name
        half_strip = math.pi / 4 * (r + k * t)
        outer = flat["face"].OuterWire
        for wire in flat["face"].Wires:
            if wire.isSame(outer):
                continue
            curve = wire.Edges[0].Curve
            is_circle = len(wire.Edges) == 1 and isinstance(curve, Part.Circle)
            c, d = wire.BoundBox.Center, wire.BoundBox.XLength
            center = c.x, c.y
            edge = wire.distToShape(outer)[0]
            if is_circle and any(abs(d - q) < 1e-3 for q in PEM_HOLES):
                gap = min((segment_gap(center, b) for b in flat["bends"]), default=99) - half_strip
                assert gap >= P.PEM_TO_BEND - 0.01, f"{name}: hardware at {center} is {gap:.2f} from a bend"
                least = {P.M3_PEM: P.M3_PEM_TO_EDGE, P.VFD_STUD_HOLE_D: 6.35, F.GROUND_STUD_HOLE_D: 7.2}[
                    min(PEM_HOLES, key=lambda q: abs(q - d))]
                assert edge + d / 2 >= least, f"{name}: hardware at {center} is {edge + d / 2:.2f} from an edge"
            else:
                pts = [q for e in wire.Edges for q in e.discretize(40)]
                gap = min((segment_gap((q.x, q.y), b) for q in pts for b in flat["bends"]), default=99) - half_strip + t + r
                assert gap >= P.CUTOUT_TO_BEND - 0.01, f"{name}: cutout at {center} is {gap:.2f} from a bend"
                assert edge >= 0.51, name
        print(f"  {name}: flat {flat['size'][0]:.1f} x {flat['size'][1]:.1f}, {len(flat['bends'])} bends, "
              f"{len(flat['face'].Wires) - 1} holes")


def test_barrier(parts):
    """The divider separates the emergency stop from every low-voltage part."""
    box = {p["name"]: p["shape"].BoundBox for p in parts}
    wall = P.PANEL_DIVIDER_X
    assert box["estop_body"].XMin > wall + P.T
    for name in ("vfd_board", "vfd_adapter", "encoder", "start_bezel", "stop_bezel"):
        assert box[name].XMax < wall, name
    assert max(box[n].YMax for n in ("estop_body", "stop_bezel")) < P.DIVIDER_Y - 5


def test_flush_screws(parts):
    """The heads are level with the panel face, and each has a 2 mm hex socket and a full countersink."""
    by = {p["name"]: p for p in parts}
    screws, panel = by["panel_screws"]["shape"], by["front_panel"]
    assert len(screws.Solids) == 4 and abs(screws.optimalBoundingBox().YMin) < 0.05
    d, depth, _ = P.PANEL_CSK
    for x, z in P.PANEL_SCREWS:
        assert screws.common(L.cyl("y", (x, z), P.PANEL_HEX[0] - 0.05, (-1, P.PANEL_HEX[1] - 0.05))).Volume < 1e-6
        cone = L.cone("y", (x, z), d - 0.05, d - 0.05 - 2 * P.T, (0, P.T))
        assert panel["shape"].common(cone).Volume < 1e-3
    flat = panel["flat"]
    assert len(flat["countersinks"]) == 4
    path = os.path.join(tempfile.mkdtemp(), "panel.dxf")
    L.write_dxf(flat, path)
    rows = [e for e in L.read_dxf(path) if e["layer"] == "COUNTERSINK"]
    assert len(rows) == 4 and all(abs(2 * e[40] - d) < 1e-3 for e in rows), rows
    nuts = by["panel_mount_nuts"]["shape"]
    assert len(nuts.Solids) == 8


def test_adapter_pins(parts):
    """The adapter's header is centered on CN1 and clears the display board."""
    s = next(p for p in parts if p["name"] == "vfd_adapter")["shape"]
    header = min(s.Solids, key=lambda q: q.BoundBox.YMin).BoundBox
    assert abs(header.Center.x - P.ADAPTER_X) < 0.2 and abs(header.Center.z - P.ADAPTER_PIN_Z) < 0.2, header
    assert header.YMin > P.VFD_BOARD_Y + P.VFD_BOARD[2]


def test_display_position(parts):
    """The stud moves with the slot, and both boards clear their neighbors at each end of its travel."""
    by = {p["name"]: p["shape"] for p in parts}
    assert abs(P.VFD_HOLES[1][0] - P.VFD_HOLES[0][0] - 205.2) < 1e-6 or "VFD_BOARD" not in P.MEASURED
    play = (P.VFD_SLOT[0] - 3.0) / 2
    assert play >= P.VFD_SLOT_PLAY
    for dx in (-play, play):
        plate = L.moved(by["vfd_slide_plate"], x=dx)
        for name in ("vfd_glass", "vfd_lens", "encoder", "encoder_shaft", "vfd_pad"):
            assert plate.distToShape(by[name])[0] > 0.5, name
    glass = by["vfd_glass"].BoundBox
    assert abs(glass.ZMin - (P.VFD_Z - P.VFD_GLASS[1] / 2 - P.VFD_NUB[1])) < 0.01
    assert abs(glass.YMax - P.VFD_TUBE_Y - P.VFD_TUBE_T) < 0.01


def test_rear_parts(parts):
    """T2 and C19 have their measured heights and places. They clear the adapter and stay on the board."""
    by = {p["name"]: p["shape"] for p in parts}
    back = P.VFD_BOARD_Y + P.VFD_BOARD[2]
    right, top = P.VFD_X + P.VFD_BOARD[0] / 2, P.VFD_Z + P.VFD_BOARD[1] / 2
    for (u, v), height in ((P.VFD_T2_AT, P.VFD_T2_H), (P.VFD_C19_AT[:2], P.VFD_C19_H)):
        s = min(by["vfd_rear_parts"].Solids, key=lambda q: math.hypot(q.BoundBox.Center.x - right + u, q.BoundBox.Center.z - top + v))
        b = s.BoundBox
        assert abs(b.YMax - back - height) < 0.01, b
        assert b.XMin > P.VFD_X - P.VFD_BOARD[0] / 2 and b.XMax < right and b.ZMax < top and b.ZMin > top - P.VFD_BOARD[1]
        assert s.distToShape(by["vfd_adapter"])[0] > 3.0
    assert abs(by["vfd_rear_parts"].BoundBox.YMax - back - P.VFD_REAR) < 0.01


def test_nub(parts):
    """Nothing enters the space around the nub."""
    nub = F.vfd_nub()
    assert abs(nub.BoundBox.Center.y - P.VFD_TUBE_Y - P.VFD_NUB_Y) < 0.01
    for p in parts:
        if p["name"] != "vfd_glass":
            assert p["shape"].distToShape(nub)[0] >= P.VFD_NUB_CLEAR, p["name"]


def test_artwork(parts):
    logo = next(p for p in parts if p["name"] == "print_logo")["shape"].BoundBox
    assert abs(logo.ZLength - 25.0) < 0.01
    root = ET.parse(F.SVG_PATH).getroot()
    assert root.get("width") == f"{P.PANEL_W:.3f}mm" and root.get("viewBox").split()[2] == f"{P.PANEL_W:.3f}"
    path = next(e for e in root.iter() if e.get("id") == "print_logo").get("d")
    ys = [float(q.split(",")[1]) for q in path.replace("M", " ").replace("L", " ").replace("Z", " ").split()]
    assert abs(max(ys) - min(ys) - 25.0) < 0.01, max(ys) - min(ys)
    solids = [p for p in parts if p["name"] in ("panel_screws", "knob_grip", "start_bezel", "stop_bezel", "estop_ring")]
    window = L.box(P.WINDOW_X0, P.WINDOW_X1, -1, 1, P.WINDOW_Z0, P.WINDOW_Z1).BoundBox
    prints = [p for p in parts if p["kind"] == "print" and p["name"] != "print_estop"]
    for p in prints:
        for s in p["shape"].Solids:
            b = s.BoundBox
            assert b.XMin > P.PANEL_X0 + 3 and b.XMax < P.PANEL_X1 - 3 and b.ZMin > P.PANEL_Z0 + 3 and b.ZMax < P.PANEL_Z1 - 3
            for q in [q.BoundBox for other in solids for q in other["shape"].Solids] + [window]:
                assert b.XMin > q.XMax or b.XMax < q.XMin or b.ZMin > q.ZMax or b.ZMax < q.ZMin, f"{p['name']} is covered"
    for i, a in enumerate(prints):
        for b in prints[i + 1:]:
            if a["shape"].BoundBox.intersect(b["shape"].BoundBox):
                assert a["shape"].common(b["shape"]).Volume < 1e-6, (a["name"], b["name"])
    ring = next(p for p in parts if p["name"] == "print_estop")["shape"]
    far = max(math.hypot(v.X - P.ESTOP_X, v.Z - P.ESTOP_Z) for v in ring.Vertexes)
    near = min(math.hypot(v.X - P.ESTOP_X, v.Z - P.ESTOP_Z) for v in ring.Vertexes)
    print(f"  ring text from radius {near:.2f} to {far:.2f}")
    assert near > P.ESTOP_HEAD[0] / 2 and far < P.ESTOP_RING[0] / 2


failed = 0
try:
    built = F.build()
    for test_name, test in [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]:
        try:
            test(built)
            print("PASS", test_name)
        except Exception:
            failed += 1
            print("FAIL", test_name)
            traceback.print_exc()
except Exception:
    traceback.print_exc()
    failed = 1
print("failed:", failed)
sys.stdout.flush()
os._exit(1 if failed else 0)
