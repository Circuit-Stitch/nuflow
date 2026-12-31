"""Tests for bay.py. Run: freecadcmd test_bay.py. It writes no files."""
import math
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bay as B  # noqa: E402
import lib as L  # noqa: E402
import params as P  # noqa: E402

PARTS = B.build()
BY = {p["name"]: p["shape"] for p in PARTS}


def test_solids_and_overlaps():
    assert not L.check_parts(PARTS), L.check_parts(PARTS)
    for p in PARTS:
        assert p["shape"].Solids and all(s.isValid() and s.isClosed() and s.Volume > 0 for s in p["shape"].Solids), p["name"]
    assert not L.overlaps(PARTS, min_volume=0.01, ignore=B.OVERLAP_OK), L.overlaps(PARTS, min_volume=0.01)


def test_flat_patterns():
    for p in (p for p in PARTS if p["kind"] == "sheet_metal"):
        flat, t = p["flat"], p["flat"]["t"]
        assert len(p["shape"].Solids) == 1 and not flat["warnings"], (p["name"], flat["warnings"])
        extra = sum(math.dist(b["p0"], b["p1"]) * math.pi / 2 * (0.5 - flat["k"]) * t * t for b in flat["bends"])
        assert abs(p["shape"].Volume - flat["face"].Area * t - extra) < 0.05, p["name"]
        print(f"  {p['name']}: blank {flat['size'][0]:.1f} x {flat['size'][1]:.1f}, {len(flat['bends'])} bends")


def test_unit_fits_the_opening():
    """The unit is lower than the strip opening and passes between the foot bolts."""
    top = max(BY[n].BoundBox.ZMax for n in ("heat_shield", "heat_shield_screws", "shield_notch_trim"))
    assert top <= P.LIP_Z0 - 1.5, top
    b = BY["bay_tray"].BoundBox
    assert abs(b.ZMin - P.BAY_FLOOR_Z) < 1e-6 and b.XMax < min(abs(x) for x, _ in P.OVEN_FEET) - 4.75


def test_every_screw_meets_its_hole():
    """Studs, nuts and screws share their axes with the sheet holes, so a rod passes through."""
    for c in P.WALL_STUDS:
        rod = L.cyl("z", c, 4.0, (P.TRAY_Z1 + 0.01, P.TRAY_Z1 + P.T))
        feet = [n for n in ("bay_divider", *(f"shield_leg_{i}" for i in range(1, 5))) if L.cyl("z", c, 7.0, (P.TRAY_Z1, P.TRAY_Z1 + P.T)).common(BY[n]).Volume > 5]
        assert len(feet) == 1 and rod.common(BY[feet[0]]).Volume < 1e-6, (c, feet)
    for c in P.SHIELD_SCREWS:
        rod = L.cyl("z", c, 4.0, (P.WALL_TOP_Z - P.T, P.HEAT_SHIELD_Z))
        ring = L.cyl("z", c, 8.0, (P.WALL_TOP_Z - P.T, P.WALL_TOP_Z))
        under = [n for n in BY if n.startswith(("bay_divider", "shield_leg")) and ring.common(BY[n]).Volume > 5]
        assert len(under) == 1 and all(rod.common(BY[n]).Volume < 1e-6 for n in (*under, "heat_shield")), (c, under)


def test_adapter_openings_match():
    for name, a in P.ADAPTERS.items():
        x0, x1, z0, z1 = a["plate"]
        for ox0, ox1, oz0, oz1 in a["openings"]:
            assert min(ox0 - x0, x1 - ox1, oz0 - z0, z1 - oz1) >= 4.0, name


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
