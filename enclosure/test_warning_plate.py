"""Checks for warning_plate.py. Run: freecadcmd test_warning_plate.py. Files go to artwork/ only."""
import math
import os
import sys
import traceback
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402
import params as P  # noqa: E402
import warning_plate as W  # noqa: E402


def test_shapes(by):
    assert L.check_parts(list(by.values())) == []
    assert not L.overlaps(list(by.values()), min_volume=0.01)
    assert all(p["pose"] == L.door_pose() for p in by.values())


def test_text(by):
    """Exactly two lines, inside the plate and clear of the rivet heads."""
    assert P.WARN_LINES == ("SOLDER OVEN", "NOT FOR FOOD")
    solids = by["door_plate_text"]["shape"].Solids
    assert len(solids) == sum(len(line.replace(" ", "")) for line in P.WARN_LINES) + 2        # and two rules
    b = by["door_plate_text"]["shape"].optimalBoundingBox()
    w, h, _ = P.WARN_PLATE
    text = [s.optimalBoundingBox() for s in solids]
    rule_x = w / 2 - P.WARN_RULE[0]
    letters = [q for q in text if abs(q.Center.x) < rule_x - 1]
    assert max(max(abs(q.XMin), abs(q.XMax)) for q in letters) < rule_x - 3.0
    assert b.ZMin > P.WARN_ZC - h / 2 + 3 and b.ZMax < P.WARN_ZC + h / 2 - 3
    heads = by["door_plate_rivets"]["shape"]
    assert by["door_plate_text"]["shape"].distToShape(heads)[0] > 1.5
    print(f"  text {max(q.XMax for q in letters) * 2:.1f} wide, {b.ZLength:.1f} high")


def test_flat_pattern(by):
    p = by["door_plate"]
    face = p["flat"]["face"]
    assert abs(p["shape"].Volume - face.Area * P.WARN_T) < 0.01 and len(face.Wires) == 3
    path = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"warning_plate_{os.getpid()}.dxf")
    L.write_dxf(p["flat"], path)
    rows = L.read_dxf(path)
    os.remove(path)
    circles = [e for e in rows if e["type"] == "CIRCLE"]
    assert len(circles) == 2 and all(abs(2 * e[40] - P.WARN_RIVET_HOLE_D) < 1e-5 for e in circles)
    assert math.isclose(abs(circles[0][10] - circles[1][10]), P.WARN_RIVETS[1][0] - P.WARN_RIVETS[0][0], abs_tol=1e-5)


def test_artwork(by):
    root = ET.parse(W.SVG_PATH).getroot()
    assert root.get("width") == f"{P.WARN_PLATE[0]:.3f}mm" and root.get("height") == f"{P.WARN_PLATE[1]:.3f}mm"
    path = next(e for e in root.iter() if e.get("id") == "door_plate_text").get("d")
    ys = [float(q.split(",")[1]) for q in path.replace("M", " ").replace("L", " ").replace("Z", " ").split()]
    b = by["door_plate_text"]["shape"].optimalBoundingBox()
    assert abs(max(ys) - min(ys) - b.ZLength) < 0.02


failed = 0
try:
    built = {p["name"]: p for p in W.build()}
    for test_name, test in [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]:
        try:
            test(built)
            print("PASS", test_name)
        except Exception:
            failed += 1
            print("FAIL", test_name)
            traceback.print_exc(file=sys.stdout)
except Exception:
    traceback.print_exc(file=sys.stdout)
    failed = 1
print("failed:", failed)
sys.stdout.flush()
os._exit(1 if failed else 0)
