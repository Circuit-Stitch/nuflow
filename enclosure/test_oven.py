"""Tests for oven.py. Run: freecadcmd test_oven.py. It writes no files.

Set NUFLOW_MEASURED to test the model with other oven sizes.
"""
import math
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402
import oven as O  # noqa: E402
import params as P  # noqa: E402

PARTS = O.build()
BY_NAME = {p["name"]: p for p in PARTS}
SHEETS = [p for p in PARTS if p["kind"] == "sheet_metal"]
MAX_BLANK = (44 * 25.4, 30 * 25.4)          # SendCutSend, bent parts
MAX_COAT = (37 * 25.4, 31 * 25.4)           # SendCutSend, powder coat


def shared(a, b):
    return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0


def test_solids_are_closed():
    for p in PARTS:
        shape = p["shape"]
        assert shape.isValid() and shape.Solids, p["name"]
        assert abs(sum(s.Volume for s in shape.Solids) - shape.Volume) < 1e-3, p["name"]
        for s in shape.Solids:
            assert s.isValid() and s.Volume > 0 and all(sh.isClosed() for sh in s.Shells), p["name"]
        for i, a in enumerate(shape.Solids):
            for b in shape.Solids[i + 1:]:
                assert shared(a, b) < 1e-3, f"{p['name']} overlaps itself"


def test_no_overlaps():
    bad = L.overlaps(PARTS, min_volume=0.01, ignore=O.OVERLAP_OK)
    assert not bad, bad


def test_flat_patterns():
    for p in SHEETS:
        flat, name = p["flat"], p["name"]
        t, face = flat["t"], flat["face"]
        assert face.isValid() and not flat["warnings"], (name, flat["warnings"])
        extra = sum(math.dist(b["p0"], b["p1"]) * math.pi / 2 * (0.5 - flat["k"]) * t * t for b in flat["bends"])
        assert abs(p["shape"].Volume - face.Area * t - extra) < 0.05, f"{name}: fold and flat differ"
        size = sorted(flat["size"], reverse=True)
        assert all(a <= b for lim in (MAX_BLANK, MAX_COAT) for a, b in zip(size, lim)), (name, size)
        web = min((a.distToShape(b)[0] for i, a in enumerate(face.Wires) for b in face.Wires[i + 1:]), default=99)
        assert web >= t, f"{name}: {web:.2f} mm between cuts"
        print(f"  {name}: blank {size[0]:.1f} x {size[1]:.1f}, {len(flat['bends'])} bends, "
              f"{len(face.Wires) - 1} cutouts, thinnest web {web:.2f}")


def test_door_opens():
    """The door clears every fixed part, and the space in front of the NUFLOW panel."""
    moving = [p for p in PARTS if "pose" in p]
    fixed = [(p["name"], p["shape"]) for p in PARTS if "pose" not in p and p["name"] != "door_gasket"]
    fixed.append(("panel and buttons", L.box(P.PANEL_X0, P.PANEL_X1, -P.BTN_HEAD[2], 20, P.PANEL_Z0, P.PANEL_Z1)))
    fixed.append(("knob", L.cyl("y", (P.ENC_X, P.ENC_Z), P.KNOB[0], (P.KNOB_Y0, 0))))
    fixed.append(("emergency stop", L.cyl("y", (P.ESTOP_X, P.ESTOP_Z), P.ESTOP_HEAD[0], (-P.ESTOP_HEAD[1], 0))))
    assert {p["name"] for p in moving} >= {"door_shell", "door_handle", "door_hinges", "door_glass_outer"}
    deepest = 0.0
    for degrees in (0, 0.5, 1, 2, 5, 10, 20, 30, 45, 60, 75, 90):
        for p in moving:
            shape = O.turn_door(p["shape"], degrees)
            for name, other in fixed:
                assert shared(shape, other) < 0.01, f"{p['name']} hits {name} at {degrees} degrees"
        # The gasket is soft. It may press against the door by a small amount only.
        press = O.turn_door(BY_NAME["door_shell"]["shape"], degrees).common(BY_NAME["door_gasket"]["shape"])
        depth = press.optimalBoundingBox().YMax - P.DOOR_T if press.Volume > 0.01 else 0.0        # rearward
        deepest = max(deepest, depth)
        assert depth < 1.0, f"the door presses the gasket {depth:.2f} mm at {degrees} degrees"
    print(f"  the door presses the gasket by up to {deepest:.2f} mm")


def test_openings_line_up():
    """A rod through each shared opening touches nothing."""
    for c in P.TRAY_SCREWS:
        assert shared(L.cyl("z", c, 4.0, (P.BODY_Z0 - 1, P.BODY_Z0 + 2)), BY_NAME["oven_floor"]["shape"]) < 1e-3
    for sx in (-1, 1):
        for z in P.PANEL_MOUNT_SCREW_Z:
            rod = L.cyl("x", (P.PANEL_MOUNT_SCREW_Y, z), 3, (sx * P.BODY_W / 2 - 3, sx * P.BODY_W / 2 + 3))
            assert shared(rod, BY_NAME["oven_skin"]["shape"]) < 1e-3
    rod = L.cyl("x", P.TC_PORT[1:], P.TC_PORT_D - 0.1, (-P.BODY_W / 2 + 6, -P.CHAMBER_XR + 1))
    assert all(shared(rod, BY_NAME[n]["shape"]) < 1e-3 for n in ("chamber_liner", "chamber_insulation"))
    rod = L.cyl("y", (P.BULB_PORT[0], P.BULB_PORT[2]), P.BULB[0], (P.CHAMBER_Y1 - 3, P.CHAMBER_Y1 + 60))
    assert all(shared(rod, BY_NAME[n]["shape"]) < 1e-3 for n in ("chamber_rear_wall", "fan_housing"))
    # The bay is empty apart from the foot bolts, the feet's screws and the rear fittings' lip.
    space = L.box(-P.TRAY_X1, P.TRAY_X1, P.PANEL_Y1, P.TRAY_Y[1], P.BAY_FLOOR_Z + 0.01, P.HEAT_SHIELD_Z + P.M4_HEAD_H)
    blocked = {p["name"] for p in PARTS if shared(space, p["shape"]) > 0.01}
    assert not blocked, blocked


def test_element_clears_its_neighbors():
    element = BY_NAME["heating_element"]["shape"]
    assert len(element.Solids) == 1
    for name in ("fan_wheel", "fan_housing", "fan_motor", "chamber_rear_wall"):
        gap = element.distToShape(BY_NAME[name]["shape"])[0]
        print(f"  element to {name}: {gap:.2f} mm")
        assert gap > 0.5, name


def test_outside_sizes():
    b = BY_NAME["oven_skin"]["shape"].BoundBox
    for got, want in ((b.XLength, P.BODY_W), (b.ZMax, P.BODY_Z1), (b.ZMin, P.BODY_Z0)):
        assert abs(got - want) < 0.01
    b = BY_NAME["door_handle"]["shape"].optimalBoundingBox()
    assert abs(b.YMin + P.HANDLE_PROJ) < 0.1 and abs(b.ZLength - P.HANDLE_H) < 0.1, b


failed = 0
for test_name, test in [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]:
    try:
        test()
        print("PASS", test_name)
    except Exception:
        failed += 1
        print("FAIL", test_name)
        traceback.print_exc(file=sys.stdout)
print("failed:", failed)
sys.stdout.flush()
os._exit(1 if failed else 0)
