"""Check the assembled enclosure model.

    freecadcmd check.py

The script builds every module again and measures the shapes. It reports:
    1. shapes that are not closed solids, and solids that overlap
    2. the clearances named in SPEC.md, the electronics bay, its air paths, and the paths that parts take during assembly
    3. the door, from closed to open, against every other part
    4. both door switches: where they release, and their travel at the hard stop
    5. the sheet metal limits, measured on the flat patterns
    6. the files from assembly.py, when they are present

ACCEPTED_* below lists every exception and its reason. An exception that no
longer applies is a failure, so the lists stay correct.

Geometry only. The script does not check air speed, temperature, strength or
the wiring design.
"""
import json
import math
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import lib as L  # noqa: E402
import params as P  # noqa: E402

V = App.Vector
MIN_OVERLAP = 0.05                  # mm3. Smaller values are rounding in the solid modeler
TOUCH = 0.02                        # mm
MIN_WEB = 1.5
MAX_BLANK = (44 * 25.4, 30 * 25.4)  # SendCutSend, bent parts
MAX_COAT = (37 * 25.4, 31 * 25.4)   # SendCutSend, powder coat

# Pairs of parts that may share volume.
ACCEPTED_OVERLAPS = {}
# Parts whose own solids may overlap.
ACCEPTED_INSIDE = {
    "tc_reader": "Vendor CAD. The connector solids overlap in the source file",
}
# Fixed parts that the closed door may touch.
ACCEPTED_DOOR_CONTACTS = {
    ("door_shell", "door_gasket"): "The gasket seals against the door's rear face",
    ("door_shell", "door_stops"): "The hard stops. They set the closed position",
    ("door_striker", "door_switch_metal"): "The striker presses both plungers",
}
# Self-clinching nuts: hole, least distance to an edge, and least distance to a bend.
PEM_LIMITS = {P.M4_PEM: (P.PEM_TO_EDGE, P.PEM_TO_BEND), P.M3_PEM: (P.M3_PEM_TO_EDGE, P.PEM_TO_BEND)}
# Pairs that must stay apart, with the least distance and the reason.
SEPARATIONS = [
    ("high_limit_bulb", "heating_element", 5.0, "The bulb must sense the air near the element, not the element"),
    ("high_limit_capillary", "heating_element", 5.0, "The capillary must not touch the element"),
    ("baffle", "heating_element", 10.0, "The element must not touch grounded metal"),
    ("heating_element", "chamber_rear_wall", 5.0, "The element must not touch grounded metal"),
    ("heating_element", "fan_wheel", 5.0, "The fan must turn freely"),
    ("heating_element", "fan_housing", 0.5, "The housing is a guess. Its lead holes are the closest point"),
    ("air_thermocouple", "sample_board", 10.0, "The control probe reads air, not the board"),
    ("air_thermocouple", "board_rail_left", 5.0, "The control probe reads air, not metal"),
    ("air_thermocouple", "heating_element", 50.0, "The control probe reads air at the board"),
    ("clip_rivets", "heating_element", 5.0, "Grounded metal behind the rear wall"),
    ("panel_ground_stud", "estop_body", 5.0, "Room for a socket, and 120 VAC terminals to grounded metal"),
    ("panel_ground_stud", "bay_divider", 5.0, "Room for a socket"),
    ("door_lead_lv", "door_lead_mains", 10.0, "Low voltage and mains stay apart"),
    ("door_lead_lv", "mains_terminal_block", 10.0, "Low voltage and mains stay apart"),
    *((lead, m, 10.0, "Low-voltage wires on the mains side stay away from mains terminals") for lead, others in (
        ("control_lead_lv", ("mains_terminal_block", "contactor", "thermostat_70c", "board_mains_sleeve", "door_lead_mains", "fuse_control",
                             "fuse_fan", "main_breaker")), ("door_lead_lv", ("contactor", "contactor_sense"))) for m in others),
    ("door_lead_lv", "estop_body", 10.0, "The low-voltage sleeve passes behind the emergency stop"),
    ("door_lead_lv", "chamber_insulation", 5.0, "The sleeve runs beside the hot insulation"),
    ("door_lead_mains", "chamber_insulation", 5.0, "The sleeve runs beside the hot insulation"),
    ("door_striker", "oven_skin", 1.0, "The striker slides past the body side"),
    ("heat_shield", "chamber_insulation", 4.9, "Air gap above the heat shield"),
    ("vfd_board", "front_panel", 1.0, "Display board to the panel flanges"),
    ("vfd_board", "encoder", 3.0, "Display board to the encoder board"),
    ("door_plate_rivets", "door_glass_outer", 8.0, "No hole may reach the space between the panes"),
    ("door_plate_rivets", "door_glass_inner", 8.0, "No hole may reach the space between the panes"),
    ("door_plate_rivets", "door_glass_spacer", 8.0, "No hole may reach the space between the panes"),
    ("door_plate", "door_window_border", 3.0, "Warning plate to the window"),
    ("door_plate", "door_handle", 100.0, "Warning plate to the handle"),
    ("door_plate", "door_hinges", 20.0, "Warning plate to the hinge plates"),
    ("door_plate_rivets", "door_gasket", 10.0, "Rivets to the gasket"),
    ("vfd_glass", "front_panel", 2.0, "Glass and its nub to the panel"),
    ("vfd_glass", "vfd_board", 1.0, "The leads hold the glass off the board"),
    ("vfd_glass", "vfd_standoffs", 1.5, "The right stud can slide toward the glass"),
    ("vfd_glass", "vfd_pad", 1.0, "The nub hangs between the pads"),
    ("vfd_glass", "vfd_adapter", 5.0, "Glass and its nub to the adapter"),
    ("vfd_adapter", "heat_shield", 5.0, "Room for the display cable below the hot side"),
    ("vfd_adapter", "control_board", 10.0, "Room for the display cable"),
    ("vfd_adapter", "shield_leg_1", 5.0, "Room for the display cable"),
    ("vfd_rear_parts", "heat_shield", 5.0, "Display board parts to the heat shield"),
    ("estop_body", "front_panel", 0.0, "The emergency stop clamps to the panel"),
    ("estop_liner", "oven_foot_bolts", 0.1, "The front right foot bolt is under the insulating liner"),
    ("estop_liner", "door_lead_lv", 3.0, "Room to pull out the emergency stop with its liner"),
    ("estop_body", "panel_mount_right", 5.0, "120 VAC terminals to grounded metal"),
    ("estop_body", "bay_divider", 5.0, "120 VAC terminals to grounded metal"),
    ("door_switch_metal", "door_switch_cover", 2.0, "Switch terminals to grounded metal"),
    ("door_switch_mains", "door_switch_lv", 5.0, "Room for the grounded barrier"),
    ("tc_reader", "boost_converter", 60.0, "The converter is noisy"),
    ("ssr", "control_board", 20.0, "The relay is hot"),
    ("tc_reader", "bay_divider", 40.0, "Thermocouple wires stay away from mains"),
    ("check_thermocouple", "contactor", 150.0, "Thermocouple wires stay away from mains"),
    ("main_breaker", "heat_shield", 0.5, "The tallest rear fitting"),
    ("high_limit_capillary", "main_breaker", 3.0, "Bare metal tube to 120 VAC terminals"),
    ("high_limit_capillary", "heat_shield", 1.0, "The tube passes the shield's notch"),
]
# The control board is on the low-voltage side, but its supply takes 120 VAC at one end.
# The checks in bay() cover that exception.
LOW_VOLTAGE = ("control_board", "tc_reader", "level_shifter", "boost_converter", "usb_isolator", "watchdog_board", "bay_fan_1", "bay_fan_2")
MAINS = ("ssr", "contactor", "mains_terminal_block", "main_switch", "main_breaker", "fuse_control", "fuse_fan",
         "high_limit_thermostat", "cord_strain_relief", "safety_relay", "thermostat_70c", "contactor_sense")
# Fittings in the rear panel. Only these, and the cord, may be behind it.
FITTINGS = ("cord_strain_relief", "main_switch", "main_breaker", "fuse_control", "fuse_fan", "high_limit_thermostat", "usb_jack")
REAR_PARTS = ("oven_rear_panel", "oven_screws", "oven_rear_bumpers", "rear_adapter_mains", "rear_adapter_lv", "adapter_screws", "power_cord", *FITTINGS)
FLOOR_PARTS = ("oven_feet", "oven_foot_bolts", "power_cord")
FITTING_OUT = 15.0                  # most that a fitting may stand out of the rear panel

FAILED = []
COUNT = 0


def check(name, ok, detail=""):
    global COUNT
    COUNT += 1
    print(f"  {'pass' if ok else 'FAIL'}  {name}{'  (' + str(detail) + ')' if detail != '' else ''}")
    if not ok:
        FAILED.append(name)


def shared(a, b):
    """Shared volume of two shapes, solid by solid."""
    total = 0.0
    if not a.BoundBox.intersect(b.BoundBox):
        return total
    for s in a.Solids:
        for t in b.Solids:
            if s.BoundBox.intersect(t.BoundBox):
                total += s.common(t).Volume
    return total


def path_hits(names, by, moves, skip):
    """Move the named parts through every offset. Return the fixed parts they hit."""
    fixed = [(n, s) for n, s in by.items() if n not in names and n not in skip]
    hits = {}
    for move in moves:
        for n in names:
            shape = L.moved(by[n], *move)
            for m, s in fixed:
                if shared(shape, s) > MIN_OVERLAP:
                    hits.setdefault((n, m), move)
    return hits


def gap(a, b):
    return a.distToShape(b)[0]


def turned(shape, degrees):
    out = shape.copy()
    out.rotate(V(0, P.HINGE_Y, P.HINGE_Z), V(1, 0, 0), degrees)
    return out


# ------------------------------------------------------------------ 1. solids

def solids(parts):
    print("\nSolids")
    bad = [p["name"] for p in parts if not p["shape"].Solids
           or not all(s.isValid() and s.isClosed() and s.Volume > 0 for s in p["shape"].Solids)]
    check("every part is made of valid closed solids", not bad, bad or f"{len(parts)} parts")
    inside = set()
    for p in parts:
        ss = p["shape"].Solids
        for i, a in enumerate(ss):
            for b in ss[i + 1:]:
                if a.BoundBox.intersect(b.BoundBox) and a.common(b).Volume > MIN_OVERLAP:
                    inside.add(p["name"])
    check("no part overlaps itself", not inside - set(ACCEPTED_INSIDE), sorted(inside - set(ACCEPTED_INSIDE)) or "")
    solid = [p for p in parts if p["kind"] != "print"]
    found = {}
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            volume = shared(a["shape"], b["shape"])
            if volume > MIN_OVERLAP:
                found[frozenset((a["name"], b["name"]))] = round(volume, 2)
    allowed = {frozenset(k) for k in ACCEPTED_OVERLAPS}
    for pair, volume in found.items():
        if pair not in allowed:
            check(f"{' and '.join(sorted(pair))} do not overlap", False, f"{volume} mm3")
    check("no two parts overlap", not set(found) - allowed, f"{len(solid) * (len(solid) - 1) // 2} pairs, "
          f"{len(set(found) & allowed)} accepted")
    unused = [k for k in ACCEPTED_INSIDE if k not in inside] + [k for k in ACCEPTED_OVERLAPS if frozenset(k) not in found]
    check("every accepted overlap still exists", not unused, unused or "")
    for name in sorted(inside & set(ACCEPTED_INSIDE)):
        print(f"        accepted: inside {name}. {ACCEPTED_INSIDE[name]}")


# ------------------------------------------------------------------ 2. clearances

def clearances(parts, by):
    print("\nClearances")
    board = by["sample_board"].BoundBox
    support = {"sample_board", "board_rail_left", "board_rail_right"} | {n for n in by if n.startswith("board_stop")}
    others = [(p["name"], p["shape"]) for p in parts if p["name"] not in support]
    edge = P.RAIL_WEB_X - P.RAIL_LEDGE          # the rails and their screws are outside this
    under = L.box(-edge, edge, board.YMin, board.YMax, board.ZMin - P.BOARD_CLEAR_BELOW, board.ZMin)
    above = L.box(board.XMin, board.XMax, board.YMin, board.YMax, board.ZMin + P.SHOW["size"][2],
                  board.ZMin + P.SHOW["size"][2] + P.BOARD_CLEAR_ABOVE)
    for name, space in ((f"{P.BOARD_CLEAR_BELOW:.0f} mm is free under the board", under),
                        (f"{P.BOARD_CLEAR_ABOVE:.0f} mm is free above the board", above)):
        hit = [n for n, s in others if shared(space, s) > MIN_OVERLAP]
        check(name, not hit, hit or "")
    gx, gy = P.BOARD_GOAL
    goal = L.box(-gx / 2, gx / 2, P.BOARD_YC - gy / 2, P.BOARD_YC + gy / 2, board.ZMin + 0.01, board.ZMin + P.BOARD_CLEAR_ABOVE)
    hit = [n for n, s in others if shared(goal, s) > MIN_OVERLAP]
    check(f"the {gx:.0f} x {gy:.0f} goal area is free", not hit, hit or "")
    size = sorted((board.XLength, board.YLength), reverse=True)
    check("the shown board fits the goal area", size[0] <= max(gx, gy) and size[1] <= min(gx, gy),
          f"{size[0]:.1f} x {size[1]:.1f}")

    # Straight lines from the element to the goal area, against the real shapes. The grille is left out.
    walls = [s for n in ("baffle_shield", "baffle", "baffle_collar", "baffle_standoffs", "chamber_liner")
             for s in by[n].Solids]
    r, n, clear = P.ELEMENT_D / 2, 0, []
    for y in P.ELEMENT_YS:
        for k in range(24):
            a = math.radians(15 * k)
            start = V(P.FAN_X + r * math.cos(a), y, P.FAN_Z + r * math.sin(a))
            for i in (-1, -0.5, 0, 0.5, 1):
                for j in (-1, 0, 1):
                    end = V(gx / 2 * i, P.BOARD_YC + gy / 2 * j, P.BOARD_Z0 + 4.0)
                    line = Part.makeLine(start, end)
                    n += 1
                    if all(gap(line, w) > 1e-6 for w in walls):
                        clear.append((k * 15, i, j))
    check("no straight path from the element to the goal area", not clear, clear[:3] or f"{n} lines")
    path = P.infrared_path()
    check("the finer path check in params.py agrees", path is None, path or "")

    for a, b, least, why in SEPARATIONS:
        d = gap(by[a], by[b])
        check(f"{a} to {b}: at least {least:g}", d >= least - 1e-6, f"{d:.2f}. {why}")
    import front_panel
    nub = front_panel.vfd_nub()
    near = sorted((gap(nub, s), n) for n, s in by.items() if n != "vfd_glass")
    check(f"nothing is within {P.VFD_NUB_CLEAR:g} mm of the display nub", near[0][0] >= P.VFD_NUB_CLEAR,
          f"closest is {near[0][1]} at {near[0][0]:.2f}")
    logo = by["print_logo"].BoundBox
    check("the logo is 25 mm tall", abs(logo.ZLength - 25.0) < 0.01, f"{logo.ZLength:.2f}")


def slots(area, sheet, axis, t):
    """The open parts of an area of a sheet, as solids. Return them and their open area."""
    x0, x1, y0, y1, z0, z1 = area
    free = L.box(x0, x1, y0, y1, z0, z1).cut(sheet)
    return free, sum(s.Volume for s in free.Solids) / t


def bay(parts, by):
    print("\nElectronics bay")
    wall = by["bay_divider"]
    left, right = P.DIVIDER_X, P.DIVIDER_X + P.T
    group = [p["name"] for p in parts if p["group"] == "electronics"]
    inside = [n for n in group if n not in FITTINGS + ("power_cord",)]
    space = L.box(-P.BODY_W / 2 + P.SKIN_T, P.BODY_W / 2 - P.SKIN_T, P.PANEL_Y1, P.BODY_REAR_Y, P.BAY_FLOOR_Z, P.WALL_TOP_Z)
    # The boards' plugs pass through the rear panel, so the reader may overhang by its sockets.
    bad = [n for n in inside if by[n].cut(space).Volume > 0.01]
    check("every electronic part is in the bay, under the heat shield", not bad, bad or f"{len(inside)} parts")
    s = by["heat_shield"].BoundBox
    bad = [n for n in inside if not (s.XMin < by[n].BoundBox.XMin and by[n].BoundBox.XMax < s.XMax
                                     and s.YMin < by[n].BoundBox.YMin and by[n].BoundBox.YMax < s.YMax)]
    check("the heat shield covers every electronic part", not bad, bad or "")
    hot = [n for n in LOW_VOLTAGE + MAINS if by[n].distToShape(by["chamber_insulation"])[0] < 15.0]
    check("electronics are at least 15 mm from the chamber insulation", not hot, hot or "")

    # Only feet, low screw heads and the cord are below the floor. Only fittings are behind the rear panel.
    low = {n: P.BODY_Z0 - s.optimalBoundingBox().ZMin for n, s in by.items() if n not in FLOOR_PARTS and s.BoundBox.ZMin < P.BODY_Z0 - 0.01}
    check("only low screw heads are below the oven floor", all(n == "tray_screws" and d <= 2.5 for n, d in low.items()),
          {n: round(d, 2) for n, d in low.items()})
    check("the feet carry the oven", abs(by["oven_feet"].BoundBox.ZMin) < 0.01 and by["tray_screws"].BoundBox.ZMin > 5.0
          and by["oven_foot_bolts"].BoundBox.ZMin > 1.0, f"screw heads are {by['tray_screws'].BoundBox.ZMin:.1f} over the bench")
    out = {n: s.optimalBoundingBox().YMax - P.BODY_REAR_Y for n, s in by.items() if s.BoundBox.YMax > P.BODY_REAR_Y + 0.05}
    bad = {n: round(d, 1) for n, d in out.items() if n not in REAR_PARTS or n in FITTINGS and d > FITTING_OUT}
    check("only normal fittings are behind the rear panel", not bad, bad or {n: round(d, 1) for n, d in out.items() if n in FITTINGS})

    check("low-voltage parts are left of the divider", all(by[n].BoundBox.XMax <= left + 1e-6 for n in LOW_VOLTAGE), "control_board also carries 120 VAC")
    check("mains parts are right of the divider", all(by[n].BoundBox.XMin >= right - 1e-6 for n in MAINS), "")
    on_wall = {"safety_relay", "contactor", "bay_fan_1", "bay_fan_2"}
    d = min(gap(by[n], wall) for n in LOW_VOLTAGE + MAINS if n not in on_wall)
    check("parts that are not on the divider clear it", d > 1.0, f"{d:.1f} at the closest")
    d, a, b = min((gap(by[a], by[b]), a, b) for a in LOW_VOLTAGE for b in MAINS)
    check("low-voltage parts are at least 10 mm from mains parts", d >= 10.0, f"{d:.1f}, {a} to {b}")
    # A thin sheet through the whole bay, inside the divider. What the divider leaves open must be small.
    # The feet bend to the right and the top flanges bend to the left, so each half is near its closed face.
    y0, y1, zm = P.DIVIDER_Y, P.DIVIDER_Y1, (P.TRAY_Z1 + P.WALL_TOP_Z) / 2
    sheet = L.fuse_all([L.box(right - 0.15, right - 0.05, y0, y1, P.TRAY_Z1, zm), L.box(left + 0.05, left + 0.15, y0, y1, zm, P.WALL_TOP_Z)])
    names = ("bay_divider", "fan_guards", "bay_grommets", "board_mains_sleeve", "divider_screws", "tray_studs", "bay_seals", "control_lead_lv")
    left_over = L.cut_all(sheet, [by[n] for n in names])
    # The bends' outside corners leave slivers that the shield and the tray close.
    bores = {round(d - 2.0) for _, w, _, _, d in P.DIVIDER_GROMMETS if w == "long"}
    fans = [L.box(left - 1, right + 1, y - 19, y + 19, P.BAY_FAN_Z - 19, P.BAY_FAN_Z + 19) for y in P.BAY_FAN_Y]
    wide = []
    for q in left_over.Solids:
        b = q.BoundBox
        a, c = b.YLength, b.ZLength
        mean = q.Volume / 0.1 / max(a, c)           # mean width of the opening
        bore = abs(a - c) < 0.1 and round(a) in bores
        if mean > 1.0 and not bore and all(shared(q, f) < q.Volume / 2 for f in fans):
            wide.append((round(b.Center.y), round(b.Center.z), round(mean, 1)))
    check("the divider has no opening but its grommets and the guarded fan holes", not wide, wide or "")

    # Vents, measured on the shapes.
    wx0, wx1, wy0, wy1 = P.INTAKE_WINDOW
    inlet, a_in = slots((wx0, wx1, wy0, wy1, P.BAY_FLOOR_Z, P.TRAY_Z1), by["bay_tray"], "z", P.T)
    y0, y1, z0, z1 = P.EXHAUST_WINDOW
    xs = P.BODY_W / 2 - P.SKIN_T
    outlet, a_out = slots((xs - P.T, xs, y0, y1, z0, z1), by["exhaust_grille"], "x", P.T)
    want = P.vent_areas()
    check("the vent slots have the planned area", abs(a_in - want[0]) < 5 and abs(a_out - want[2]) < 5, f"cm2: intake {a_in / 100:.1f}, exhaust {a_out / 100:.1f}")
    blocked = shared(L.moved(inlet, z=-P.T), by["oven_floor"]) + shared(L.moved(outlet, x=P.T), by["oven_skin"])
    check("the windows behind the slots are open", blocked < MIN_OVERLAP, f"{blocked:.2f} mm3")
    for name, vent, step in (("intake", inlet, (0, 0, 1)), ("exhaust", outlet, (-1, 0, 0))):
        hit = {}
        for k in range(1, 5):
            shape = L.moved(vent, *(P.T * k * v for v in step))
            for n, s in by.items():
                if n not in ("bay_tray", "exhaust_grille"):
                    v = shared(shape, s) / P.T
                    if v > 1:
                        hit[n] = max(hit.get(n, 0), round(v))
        lost = sum(hit.values()) / (a_in if name == "intake" else a_out)
        check(f"parts cover less than a third of the {name} within 6 mm", lost < 0.33, f"{lost:.0%} {hit or ''}")

    # The insulating liner must stand between the emergency stop's contact blocks and all grounded metal beside them.
    live = by["estop_body"].common(L.box(-300, 300, P.PANEL_Y1 + 12.5, 100, 0, 100))
    liner = by["estop_liner"]
    flanges = by["front_panel"].common(L.box(-300, 300, P.PANEL_Y1 + 3.0, 100, 0, 100))
    metal = {n: by[n] for n in ("oven_foot_bolts", "bay_tray", "heat_shield", "panel_mount_right", "bay_divider", "panel_ground_stud", "shield_leg_3")}
    bare = []
    for n, s in {"panel flanges": flanges, **metal}.items():
        d, pts, _ = live.distToShape(s)
        if d < 15.0 and Part.makeLine(*pts[0]).common(liner).Length < 0.2:
            bare.append((n, round(d, 2)))
    check("the liner is between the emergency stop's terminals and grounded metal", not bare, bare or "")
    b, q = live.BoundBox, liner.BoundBox
    check("the liner reaches past the emergency stop's terminals", q.YMax >= b.YMax + 8.0, f"{q.YMax - b.YMax:.1f}")

    # Panel screws.
    b = by["panel_screws"].optimalBoundingBox()
    check("the panel screws are level with the panel face", abs(b.YMin) < 0.05, f"{b.YMin:.3f}")
    d = min(gap(by["panel_screws"], by[n]) for n in ("panel_mount_left", "panel_mount_right"))
    check("the screw cones clear the brackets", d >= 0.15, f"{d:.2f}")

    # The 120 VAC end of the control board must be closed in, apart from the board's slot and the sleeve.
    cover, board = by["control_board_cover"], by["control_board"].BoundBox
    c = cover.BoundBox
    check("the cover hides the supply end of the control board", c.XMin < board.XMin and c.XMax > board.XMax and c.YMax > board.YMax
          and c.ZMax > board.ZMax and abs(c.ZMin - P.TRAY_Z1) < 1e-6, "")
    front = L.box(c.XMin, c.XMax, c.YMin + 0.1, c.YMin + 0.2, c.ZMin, c.ZMax)
    space = [sum(s.Volume for s in x.Solids) / 0.1 for x in (front.cut(cover), front.cut(cover).cut(by["control_board"]))]
    check("the cover's front is closed around the board", space[1] < 200, f"slot {space[0]:.0f} mm2, {space[1]:.0f} mm2 of it open")
    sleeve = by["board_mains_sleeve"].BoundBox
    check("the supply sleeve runs from the mains side into the cover", sleeve.XMax > right + 5 and sleeve.XMin < c.XMax - 5, "")

    # Free space above the SSR plate, where the fans blow.
    b = by["ssr_plate"].BoundBox
    column = L.box(b.XMin, b.XMax, b.YMin, b.YMax, by["ssr"].BoundBox.ZMax + 0.01, P.WALL_TOP_Z - 0.01)
    hit = [n for n, s in by.items() if shared(column, s) > MIN_OVERLAP]
    check("nothing is between the SSR and the heat shield", not hit, hit or f"{column.BoundBox.ZLength:.1f} mm")


# ------------------------------------------------------------------ air paths

AIR_PITCH = 3.0                     # mm. Openings that are smaller than this in either direction may be missed


def air_paths(parts, by):
    """Fill the free space from three points on a grid, and report which spaces join.

    A step between two grid points is blocked when a surface crosses it. The fans
    are treated as closed. Only the air slots and the fans may join the low-voltage
    side, the mains side, and the hot space around the chamber.
    """
    print("\nAir paths")
    lo = np.array([-P.BODY_W / 2 + P.SKIN_T + 0.37, P.PANEL_Y1 + 0.41, P.BAY_FLOOR_Z + 0.53])
    hi = np.array([P.BODY_W / 2 - P.SKIN_T, P.BODY_REAR_Y - P.SKIN_T, P.CHAMBER_Z0 + 40.0])
    axes = [np.arange(lo[i], hi[i], AIR_PITCH) for i in range(3)]
    size = tuple(len(a) for a in axes)
    walls = [np.zeros(tuple(n - (i == k) for i, n in enumerate(size)), bool) for k in range(3)]
    for p in parts:
        box = p["shape"].BoundBox
        if p["kind"] == "print" or box.ZMin > hi[2] or box.YMin > hi[1] + 1 or box.YMax < lo[1]:
            continue
        points, faces = p["shape"].tessellate(0.2)
        tri = np.array([[tuple(points[i]) for i in f] for f in faces])
        for k in range(3):
            block_steps(tri, k, axes, walls[k])
    # The fans close their own holes.
    i = np.searchsorted(axes[0], P.DIVIDER_X + P.T / 2) - 1
    for y in P.BAY_FAN_Y:
        d = np.hypot(axes[1][:, None] - y, axes[2][None, :] - P.BAY_FAN_Z)
        walls[0][i - 1:i + 2][:, d < P.BAY_FAN_HOLE_D / 2 + 0.5] = True
    seeds = {"low-voltage side": (-100.0, 200.0, 62.0), "mains side": (165.0, 220.0, 66.0), "hot space": (0.0, 250.0, 84.0)}
    where = {n: tuple(int(np.argmin(abs(axes[i] - c[i]))) for i in range(3)) for n, c in seeds.items()}
    filled = {n: flood(at, size, walls) for n, at in where.items()}
    for a, b in (("low-voltage side", "mains side"), ("low-voltage side", "hot space"), ("mains side", "hot space")):
        check(f"no open path from the {a} to the {b}, apart from the fans", not filled[a][where[b]],
              f"{filled[a].sum() * AIR_PITCH ** 3 / 1e6:.1f} L filled, {AIR_PITCH:g} mm grid")
    # The fill must reach the air slots, or the test proves nothing.
    x0, x1, y0, y1 = P.INTAKE_WINDOW
    near = [filled["low-voltage side"][np.argmin(abs(axes[0] - x)), np.argmin(abs(axes[1] - (y0 + y1) / 2)), 1:4].any() for x in (x0 + 10, (x0 + x1) / 2)]
    y0, y1, z0, z1 = P.EXHAUST_WINDOW
    near += [filled["mains side"][-3:, np.argmin(abs(axes[1] - y)), np.argmin(abs(axes[2] - (z0 + z1) / 2))].any() for y in (y0 + 10, y1 - 10)]
    check("both sides reach their air slots", all(near), "")


def block_steps(tri, k, axes, wall):
    """Mark the grid steps along axis k that a triangle crosses."""
    u, v = [i for i in range(3) if i != k]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    area = (b[:, u] - a[:, u]) * (c[:, v] - a[:, v]) - (b[:, v] - a[:, v]) * (c[:, u] - a[:, u])
    low, high = tri.min(axis=1), tri.max(axis=1)
    for n in np.nonzero(abs(area) > 1e-9)[0]:
        i0, i1 = np.searchsorted(axes[u], (low[n, u], high[n, u]))
        j0, j1 = np.searchsorted(axes[v], (low[n, v], high[n, v]))
        if i0 == i1 or j0 == j1:
            continue
        pu, pv = np.meshgrid(axes[u][i0:i1], axes[v][j0:j1], indexing="ij")
        s = ((pu - a[n, u]) * (c[n, v] - a[n, v]) - (pv - a[n, v]) * (c[n, u] - a[n, u])) / area[n]
        t = ((b[n, u] - a[n, u]) * (pv - a[n, v]) - (b[n, v] - a[n, v]) * (pu - a[n, u])) / area[n]
        inside = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
        if not inside.any():
            continue
        depth = a[n, k] + s * (b[n, k] - a[n, k]) + t * (c[n, k] - a[n, k])
        step = np.searchsorted(axes[k], depth[inside]) - 1
        ii, jj = np.nonzero(inside)
        good = (step >= 0) & (step < wall.shape[k])
        at = [None] * 3
        at[u], at[v], at[k] = ii[good] + i0, jj[good] + j0, step[good]
        wall[tuple(at)] = True


def flood(start, size, walls):
    """Every grid point that joins start without crossing a wall."""
    full = np.zeros(size, bool)
    full[start] = True
    count = 0
    while full.sum() != count:
        count = full.sum()
        for k in range(3):
            n = size[k]
            now = np.moveaxis(full, k, 0)               # a view, so writes reach full
            shut = np.moveaxis(walls[k], k, 0)
            for i in range(n - 1):
                now[i + 1] |= now[i] & ~shut[i]
            for i in range(n - 2, -1, -1):
                now[i] |= now[i + 1] & ~shut[i]
    return full


# ------------------------------------------------------------------ assembly paths

def paths(parts, by):
    """Slide the parts that must pass an opening along their route, against the final positions of the rest."""
    print("\nAssembly paths")
    # Front panel off, rear plugs out, and the leads in LOOSE unplugged.
    out = {"front_panel"} | {p["name"] for p in parts if p["group"] in ("panel", "display", "controls", "estop", "artwork")
                             and not p["name"].startswith("panel_mount")}
    unit = [n for n in by if n.startswith(("bay_", "shield_leg_")) and n not in FIXED or n in UNIT] + [
        p["name"] for p in parts if p["group"] == "electronics" and p["name"] not in FITTINGS + ("power_cord",) and not p["name"].startswith("bay_")]
    hits = path_hits(unit, by, [(0, -y, 0.3) for y in range(0, 471, 5)], out | LOOSE)
    check("the electronics unit slides out through the strip opening in one piece", not hits, hits or f"{len(unit)} parts, after {sorted(LOOSE)} are freed")
    rear = ["oven_rear_panel", "rear_adapter_mains", "rear_adapter_lv", "adapter_screws", *FITTINGS]
    hits = path_hits(rear, by, [(0, y, 0) for y in range(2, 91, 4)], {"bay_seals", "power_cord", "high_limit_capillary", "oven_screws", "oven_rear_bumpers"})
    check("the rear panel comes away with its fittings", not hits, hits or "")
    # With the door open, the board frame lifts over the collars and slides out.
    door = {p["name"] for p in parts if "pose" in p}
    frame = [n for n in by if n.startswith(("crossbar_", "board_rail_", "board_stop_"))] + ["rail_screws", "sample_board"]
    lift = P.FRAME_COLLAR[0] / 2 - P.RACK_WIRE_D / 2 + P.CROSSBAR_NOTCH[1] + 0.5
    moves = [(0, 0, lift * i / 4) for i in range(5)] + [(0, -y, lift) for y in range(5, 361, 5)]
    hits = path_hits(frame, by, moves, door)
    check("the board frame lifts out in one piece", not hits, hits or f"lift {lift:.1f} mm")
    slid = path_hits(frame, by, [(0, s * 3.0, 0) for s in (-1, 1)], door)
    check("the collars stop the frame in both directions", any("frame_collars" in k for k in slid), "")
    import internals
    pts = internals.capillary_path()
    slack = P.CAPILLARY[1] - sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
    check("the capillary has slack for the rear panel", slack >= 150.0, f"{slack:.0f} mm")


# Parts of the unit whose names do not start with bay_ or shield_leg_.
UNIT = ("heat_shield", "heat_shield_screws", "tray_studs", "tray_nuts", "divider_screws", "fan_guards", "divider_trim", "shield_notch_trim",
        "shield_front_trim")
# Parts that stay in the oven.
FIXED = ("bay_ledge_left", "bay_ledge_right", "bay_ledge_front", "bay_seals")
# Flexible parts and the tray's own screws. Free them before the unit moves.
# bay_seals is soft foam. It bends as the shield's screw heads pass.
LOOSE = {"bay_seals", "tray_screws", "high_limit_capillary", "air_thermocouple", "check_thermocouple", "door_lead_mains", "door_lead_lv"}


# ------------------------------------------------------------------ 3. door

def door(parts, by):
    print("\nDoor")
    moving = [p for p in parts if "pose" in p]
    fixed = [p for p in parts if "pose" not in p]
    want = {p["name"] for p in parts if p["name"].startswith("door_")} - {
        "door_gasket", "door_stops", "door_stop_screws", "door_switch_bracket", "door_switch_cover", "door_switch_barrier", "door_switch_mains",
        "door_switch_lv", "door_switch_metal", "door_switch_screws", "door_lead_mains", "door_lead_lv", "door_lead_grommets"}
    check("the right parts move with the door", want == {p["name"] for p in moving}, len(moving))
    for p in moving:
        assert p["pose"] == L.door_pose(), p["name"]

    touching = set()
    for m in moving:
        box = App.BoundBox(m["shape"].BoundBox)
        box.enlarge(2 * TOUCH)
        touching |= {(m["name"], f["name"]) for f in fixed
                     if box.intersect(f["shape"].BoundBox) and gap(m["shape"], f["shape"]) < TOUCH}
    extra, missing = touching - set(ACCEPTED_DOOR_CONTACTS), set(ACCEPTED_DOOR_CONTACTS) - touching
    check("the closed door touches only the accepted parts", not extra, sorted(extra) or "")
    check("the closed door touches every accepted part", not missing, sorted(missing) or "")
    for pair in sorted(touching - extra):
        print(f"        accepted: {pair[0]} on {pair[1]}. {ACCEPTED_DOOR_CONTACTS[pair]}")

    angles = [0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4] + list(range(6, int(P.DOOR_OPEN_DEG), 2)) + [P.DOOR_OPEN_DEG]
    hits, closest = {}, {}
    watch = ("estop_head", "knob_grip", "front_panel", "oven_lip", "door_switch_cover", "start_cap", "stop_cap")
    for a in angles:
        for m in moving:
            shape = turned(m["shape"], a)
            for f in fixed:
                volume = shared(shape, f["shape"])
                if volume > MIN_OVERLAP:
                    hits.setdefault((m["name"], f["name"]), []).append((a, round(volume, 2)))
            if a >= 2 and m["name"] in ("door_shell", "door_handle", "door_striker", "door_hinges") and (a % 10 == 0 or a == 2):
                for name in watch:
                    d = gap(shape, by[name])
                    if d < closest.get(name, (1e9,))[0]:
                        closest[name] = (d, m["name"], a)
    for pair, where in hits.items():
        check(f"{pair[0]} clears {pair[1]}", False, where[:4])
    check(f"the door opens to {P.DOOR_OPEN_DEG:g} degrees without a collision", not hits, f"{len(angles)} angles")
    for name, (d, part, a) in sorted(closest.items(), key=lambda q: q[1][0]):
        print(f"        closest to {name}: {d:.2f}, {part} at {a:g} degrees")


# ------------------------------------------------------------------ 4. door switches

def switches(by):
    """Follow the striker's rear face on each plunger's axis as the door turns."""
    print("\nDoor switches")
    striker = by["door_striker"]
    base = P.DS_THREAD_BASE_Y

    def plunger(x, degrees):
        """Plunger length, from the thread base to the striker. None when the striker is out of reach."""
        axis = Part.makeLine(V(x, -400, P.DS_Z), V(x, base, P.DS_Z))
        cut = turned(striker, degrees).common(axis)
        return base - max(v.Y for v in cut.Vertexes) if cut.Vertexes else None

    # Moving the plunger past the operating point is overtravel. The point varies by Z15_OP_TOL.
    for x, name in zip(P.DS_X, P.DS_NAMES):
        closed = plunger(x, 0.0)
        over = P.Z15_OP - closed
        worst = over - P.Z15_OP_TOL
        check(f"{name}: closes before the hard stop", worst > 0.5, f"{over:.2f} mm before it, {worst:.2f} at worst")
        spare = P.Z15_OT - over - P.Z15_OP_TOL
        check(f"{name}: has travel left at the hard stop", spare > 0.5, f"{spare:.2f} mm at worst")

        def release(op):
            """Door angle where the switch releases, for an operating point op."""
            lo, hi = 0.0, 5.0
            for _ in range(30):
                mid = (lo + hi) / 2
                now = plunger(x, mid)
                lo, hi = (lo, mid) if now is None or now > op + P.Z15_MD else (mid, hi)
            return hi
        first, late = release(P.Z15_OP), release(P.Z15_OP + P.Z15_OP_TOL)
        top = late * math.pi / 180 * (P.DOOR_Z1 - P.HINGE_Z)
        check(f"{name}: releases as the door starts to open", late < 1.5,
              f"{first:.2f} degrees, {late:.2f} at worst, which is {top:.1f} mm at the door top")
    d = gap(by["door_shell"], by["door_stops"])
    check("the hard stops touch the closed door", d < TOUCH, f"{d:.3f}")
    leak = (P.DS_OT_SET + P.Z15_OP_TOL + P.Z15_MD) / (P.DS_Z - P.HINGE_Z) * (P.CHAMBER_Z1 - P.HINGE_Z)
    print(f"        the door gap at the chamber top is about {leak:.1f} mm when the last switch releases")


# ------------------------------------------------------------------ 5. sheet metal

def segment_gap(p, bend):
    (x, y), (x0, y0), (x1, y1) = p, bend["p0"], bend["p1"]
    dx, dy = x1 - x0, y1 - y0
    f = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (x0 + f * dx, y0 + f * dy))


def flat_patterns(parts):
    print("\nFlat patterns")
    for p in (p for p in parts if p["kind"] == "sheet_metal"):
        name, flat = p["name"], p["flat"]
        t, r, k, face, bends = flat["t"], flat["r_in"], flat["k"], flat["face"], flat["bends"]
        half = math.pi / 4 * (r + k * t)            # bend centerline to tangent line
        bad = list(flat["warnings"])
        if len(p["shape"].Solids) != 1 or len(face.Wires) < 1 or not face.isValid():
            bad.append("the part is not one solid with one valid outline")
        # The neutral line sets the bend strip's length, so the folded bend holds a little more metal.
        extra = sum(math.dist(b["p0"], b["p1"]) * math.pi / 2 * (0.5 - k) * t * t for b in bends)
        if abs(p["shape"].Volume + flat.get("machined_volume", 0.0) - face.Area * t - extra) > 0.05:
            bad.append("the folded part and the flat pattern differ")
        size = sorted(flat["size"], reverse=True)
        limits = (MAX_BLANK, MAX_COAT) if p["material"].startswith("crs") else (MAX_BLANK,)
        if bends and any(a > b for lim in limits for a, b in zip(size, lim)):
            bad.append(f"the blank is {size[0]:.0f} x {size[1]:.0f}")
        inner = [w for w in face.Wires if not w.isSame(face.OuterWire)]
        to_bend = web = 99.0
        for i, w in enumerate(inner):
            c, d = w.BoundBox.Center, w.BoundBox.XLength
            circle = len(w.Edges) == 1 and isinstance(w.Edges[0].Curve, Part.Circle)
            if circle and d < t:
                bad.append(f"a {d:.2f} hole is smaller than the sheet thickness")
            edge = w.distToShape(face.OuterWire)[0]
            web = min([web, edge] + [w.distToShape(q)[0] for q in inner[i + 1:]])
            limit = next((v for hole, v in PEM_LIMITS.items() if circle and abs(d - hole) < 1e-3), None)
            if limit:
                near = min((segment_gap((c.x, c.y), b) for b in bends), default=99) - half
                if near < limit[1] - 0.01:
                    bad.append(f"a nut is {near:.1f} from a bend")
                if edge + d / 2 < limit[0] - 0.01:
                    bad.append(f"a nut is {edge + d / 2:.1f} from an edge")
                continue
            if bends:
                pts = [(q.x, q.y) for e in w.Edges for q in e.discretize(24)]
                to_bend = min(to_bend, min(segment_gap(q, b) for q in pts for b in bends) - half + t + r)
        if web < MIN_WEB:
            bad.append(f"the thinnest web is {web:.2f}")
        if to_bend < P.CUTOUT_TO_BEND - 0.01:
            bad.append(f"a cutout is {to_bend:.1f} from the outside of a bend")
        check(name, not bad, "; ".join(bad) or f"{size[0]:.1f} x {size[1]:.1f}, {len(bends)} bends, {len(inner)} cutouts, "
              f"web {web:.1f}" if inner else f"{size[0]:.1f} x {size[1]:.1f}, {len(bends)} bends")

# ------------------------------------------------------------------ 6. files

def files(parts):
    path = os.path.join(P.OUT, "meshes", "scene.json")
    print("\nFiles")
    if not os.path.exists(path):
        print("        not checked. Run assembly.py first")
        return
    import Mesh
    scene = json.load(open(path))
    rows = {r["name"]: r for r in scene["parts"]}
    check("scene.json lists the same parts", set(rows) == {p["name"] for p in parts}, len(rows))
    stale, open_meshes, no_file, bad_dxf = [], [], [], []
    for p in parts:
        row = rows.get(p["name"])
        if not row:
            continue
        mesh = Mesh.Mesh(os.path.join(P.OUT, "meshes", row["mesh"]))
        a, b = mesh.BoundBox, p["shape"].optimalBoundingBox()
        if max(abs(a.XMin - b.XMin), abs(a.XMax - b.XMax), abs(a.YMin - b.YMin), abs(a.YMax - b.YMax),
               abs(a.ZMin - b.ZMin), abs(a.ZMax - b.ZMax)) > 0.15:
            stale.append(p["name"])
        if mesh.hasNonManifolds() or not mesh.isSolid():
            open_meshes.append(p["name"])
        if p["kind"] != "print" and not os.path.exists(os.path.join(P.OUT, "step", p["name"] + ".step")):
            no_file.append(p["name"])
        if p["flat"]:
            cut = [e for e in L.read_dxf(os.path.join(P.OUT, "dxf", p["name"] + ".dxf")) if e["layer"] == "CUT"]
            ends = [(e[c], e[c + 10]) for e in cut if e["type"] == "LINE" for c in (10, 11)]
            ends += [(e[10] + e[40] * math.cos(math.radians(e[k])), e[20] + e[40] * math.sin(math.radians(e[k])))
                     for e in cut if e["type"] == "ARC" for k in (50, 51)]
            if any(sum(math.dist(q, s) < 1e-3 for s in ends) != 2 for q in ends):
                bad_dxf.append(p["name"])
    want = {p["name"] for p in parts if p["kind"] != "print"} | {"nuflow"}
    flats = {p["name"] for p in parts if p["flat"]}
    old = [f for d, ext, names in (("step", ".step", want), ("dxf", ".dxf", flats)) for f in os.listdir(os.path.join(P.OUT, d))
           if f.endswith(ext) and f[:-len(ext)] not in names]
    old += [f for f in os.listdir(os.path.join(P.OUT, "meshes")) if f.endswith(".stl") and f not in {r["mesh"] for r in rows.values()}]
    check("no file of a deleted part is left", not old, old or "")
    check("each mesh matches its part", not stale, stale or "")
    check("each part has a STEP file", not no_file, no_file or "")
    check("each DXF has closed outlines", not bad_dxf, bad_dxf or "")
    if open_meshes:
        print(f"        meshes with open or shared edges, for rendering only: {open_meshes}")


def main():
    print("Layout")
    for name, ok, detail in P.checks():
        if not ok:
            check(name, ok, detail)
    check("params.py layout checks", all(ok for _, ok, _ in P.checks()), len(P.checks()))
    parts = L.collect()
    by = {p["name"]: p["shape"] for p in parts}
    solids(parts)
    clearances(parts, by)
    bay(parts, by)
    air_paths(parts, by)
    paths(parts, by)
    door(parts, by)
    switches(by)
    flat_patterns(parts)
    files(parts)
    print("\nNot decided by any check")
    for name, detail in P.unknowns():
        print(f"  unknown  {name}. {detail}")
    print(f"\n{COUNT} checks, {len(FAILED)} failed" + "".join(f"\n  {f}" for f in FAILED))
    return 1 if FAILED else 0


try:
    code = main()
except Exception:
    traceback.print_exc(file=sys.stdout)
    code = 2
sys.stdout.flush()
os._exit(code)
