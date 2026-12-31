"""The electronics bay under the chamber: tray, divider, heat shield, ledges, seals, vents and rear adapter plates.

Build:  NUFLOW_MODULES=bay freecadcmd build_all.py
Test:   freecadcmd test_bay.py

The tray carries every electronic part except the fittings in the rear panel.
The tray, the divider, the four legs and the heat shield are one unit. It slides
in through the strip opening. The ledges are fixed to the oven body. Foam strips
between them and the shield keep hot air out of the bay. Positions come from
params.py.
"""
import math

import Part

import lib as L
import params as P
from internals import M4_HEAD, M4_NUT, M5_NUT, bolt, capillary_path, hexagon, rivet, tc_lead_centers

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
SKIN_X = P.BODY_W / 2 - P.SKIN_T            # inner face of the oven side
M4_CLINCH = (7.9, 2.0)                      # clinch nut above the sheet: diameter and height
RAIL_SCREW_Z = (42.0, 60.0)                 # DIN rail screws

OVERLAP_OK = ()


# ================================================================ sheet metal
def tray():
    s = L.flat_plate("crs_16ga", -P.TRAY_X1, P.TRAY_X1, *P.TRAY_Y, "bay_tray")
    for c in P.WALL_STUDS + P.SSR_PLATE_STUDS:
        s.hole(*c, P.TRAY_STUD_HOLE_D)
    s.hole(*P.MAIN_GROUND, P.MAIN_GROUND_HOLE_D)
    for c in P.TRAY_SCREWS:
        s.hole(*c, P.M4_PEM)
    for i in range(P.INTAKE["n"]):
        s.slot(P.INTAKE["x0"] + i * P.INTAKE["pitch"], P.INTAKE["y"], *P.INTAKE["slot"])
    return L.sheet_part("bay_tray", "bay", s, (0, 0, P.BAY_FLOOR_Z), X, Y,
                        note="Flush studs and clinch nuts. No powder coat under the SSR plate, at the ground stud, at the feet or on the lower face. "
                             "Drill the holes for the boards, the terminal block and the ground bar after those parts are measured")


def divider():
    """The grounded wall between mains and low voltage. One sheet with two folds, seen from above.

    The front wall stands beside the emergency stop. Its front part clears the
    panel's flange. The cross wall is the root. The long wall runs to the rear.
    """
    z0, z1, yc = P.TRAY_Z1, P.WALL_TOP_Z, P.DIVIDER_Y
    s = L.Sheet("crs_16ga", P.DIVIDER_X, P.PANEL_DIVIDER_X + P.T, z0, z1, "bay_divider")
    for sx in (-1, 1):
        s.hole(P.CONTACTOR_AT[0] + sx * P.CONTACTOR_HOLES[0] / 2, P.CONTACTOR_AT[1], P.M4_CLEAR)
    # On both side walls u is Z. v is the distance from the cross wall's outer face.
    front = s.flange("E", yc - P.PANEL_DIVIDER_Y[0], span=(z0, z1))
    long = s.flange("W", P.DIVIDER_Y1 - yc + P.T, span=(z0, z1), up=False)

    def fv(y):
        return yc - y

    def lv(y):
        return y - yc + P.T
    foot = front.flange("W", P.WALL_FLANGE, span=tuple(fv(y) for y in P.FRONT_FOOT_Y))
    top = front.flange("E", P.WALL_FLANGE, span=tuple(fv(y) for y in P.FRONT_TOP_Y))
    foot.hole(fv(P.WALL_STUDS[0][1]), P.WALL_NUT_V, P.M4_CLEAR)
    top.hole(fv(P.SHIELD_SCREWS[0][1]), P.WALL_NUT_V, P.M4_PEM)
    low, end = P.PANEL_DIVIDER_Z0 + 0.5, P.TRAY_Y[0] - 1.0
    front.poly([(z0 - 1, fv(end)), (low, fv(end)), (low, fv(P.PANEL_DIVIDER_Y[0]) + 1), (z0 - 1, fv(P.PANEL_DIVIDER_Y[0]) + 1)])
    for a, b in P.LONG_SPANS:
        foot = long.flange("W", P.WALL_FLANGE, span=(lv(a), lv(b)), up=False)
        top = long.flange("E", P.WALL_FLANGE, span=(lv(a), lv(b)))
        for x, y in P.WALL_STUDS[1:5]:
            if a < y < b:
                foot.hole(lv(y), P.WALL_NUT_V, P.M4_CLEAR)
        for x, y in P.SHIELD_SCREWS[1:3]:
            if a < y < b:
                top.hole(lv(y), P.WALL_NUT_V, P.M4_PEM)
    pitch, hole = P.BAY_FAN[2:]
    for y in P.BAY_FAN_Y:
        long.hole(P.BAY_FAN_Z, lv(y), P.BAY_FAN_HOLE_D)
        for sy, sz in FAN_CORNERS:
            long.hole(P.BAY_FAN_Z + sz * pitch / 2, lv(y + sy * pitch / 2), hole)
    for z in RAIL_SCREW_Z:
        long.hole(z, lv(P.BAY_ITEMS["safety_relay"]["pos"][1]), P.M4_CLEAR)
    for _, wall, y, z, d in P.DIVIDER_GROMMETS:
        (front if wall == "front" else long).hole(z, fv(y) if wall == "front" else lv(y), d)
    return L.sheet_part("bay_divider", "bay", s, (0, yc, 0), X, Z,
                        note="Grounded at every foot stud. 120 VAC stays on its right and behind the cross wall")


FAN_CORNERS = ((-1, -1), (1, 1))            # two screws hold each fan and its guard


def legs():
    out = []
    for i, (side, y) in enumerate(P.SHIELD_LEGS, 1):
        a, b = y, y + P.SHIELD_LEG_W
        s = L.Sheet("crs_16ga", a, b, P.TRAY_Z1, P.WALL_TOP_Z, f"shield_leg_{i}")
        foot = s.flange("S", P.WALL_FLANGE, span=(a, b), up=side < 0)
        top = s.flange("N", P.WALL_FLANGE, span=(a, b), up=side < 0)
        foot.hole((a + b) / 2, P.WALL_NUT_V, P.M4_CLEAR)
        top.hole((a + b) / 2, P.WALL_NUT_V, P.M4_PEM)
        x = -P.SHIELD_LEG_X if side < 0 else P.SHIELD_LEG_X - P.T
        out.append(L.sheet_part(f"shield_leg_{i}", "bay", s, (x, 0, 0), Y, Z, note="Holds one corner of the heat shield"))
    return out


def heat_shield():
    s = L.Sheet("ss304_20ga", *P.HEAT_SHIELD_X, *P.HEAT_SHIELD_Y, "heat_shield")
    for edge in "EW":
        s.flange(edge, P.HEAT_SHIELD_DROP, span=P.HEAT_SHIELD_Y, up=False)
    for x, y in P.SHIELD_SCREWS:
        s.hole(x, y, P.M4_CLEAR)
    x0, x1, y0 = P.SHIELD_NOTCH
    end = P.HEAT_SHIELD_Y[1] + 1
    s.poly([(x0, y0), (x1, y0), (x1, end), (x0, end)])
    return L.sheet_part("heat_shield", "bay", s, (0, 0, P.HEAT_SHIELD_Z - P.SHIELD_T), X, Y,
                        note="Covers all the electronics, with an air gap above it. The rear notch passes the heater wires, fan wires and capillary")


def exhaust_grille():
    y0, y1, z0, z1 = P.EXHAUST_PLATE
    s = L.flat_plate("crs_16ga", y0, y1, z0, z1, "exhaust_grille")
    for i in range(P.EXHAUST["n"]):
        s.slot(P.EXHAUST["y0"] + i * P.EXHAUST["pitch"], P.EXHAUST["z"], *P.EXHAUST["slot"])
    for c in P.EXHAUST_RIVETS:
        s.hole(*c, P.WARN_RIVET_HOLE_D)
    return L.sheet_part("exhaust_grille", "bay", s, (SKIN_X - P.T, 0, 0), Y, Z, note="Inside the right skin, over a window cut in it. Ground it. Mask the powder coat at the ground screw")


def rear_adapters():
    out = []
    for name, a in P.ADAPTERS.items():
        x0, x1, z0, z1 = a["plate"]
        s = L.flat_plate("crs_16ga", x0, x1, z0, z1, name)
        for _, sheet, kind, x, z, size in P.REAR_CUTS:
            if sheet == name:
                s.hole(x, z, size) if kind == "circle" else s.rect(x, z, *size)
        for c in P.ADAPTER_SCREWS[name]:
            s.hole(*c, P.M3_CLEAR)
        out.append(L.sheet_part(name, "bay", s, (0, P.BODY_REAR_Y + P.T, 0), X, Z,
                                note="Lies on the CO-14's rear panel. Ground it. Mask the powder coat at the ground screw" + ("" if "mains" in name else ". Covers the two original openings")))
    return out


def ledges():
    """Three fixed strips around the heat shield, on the oven's sides and behind its lip."""
    (y0, y1), half, out = P.LEDGE_Y, P.BODY_W / 2 - P.SKIN_T, []
    for name, s in (("bay_ledge_left", -1), ("bay_ledge_right", 1)):
        a, b = sorted((s * P.LEDGE_X, s * half))
        p = L.Sheet("crs_16ga", a, b, y0, y1, name)
        side = p.flange("E" if s > 0 else "W", P.LEDGE_FLANGE)
        for y, _ in P.LEDGE_RIVETS:
            side.hole(y, P.LEDGE_RIVET_V, P.WARN_RIVET_HOLE_D)
        x, y = P.LEDGE_NOTCH
        p.poly([(s * (P.LEDGE_X - 1), y), (s * x, y), (s * x, y1 + 1), (s * (P.LEDGE_X - 1), y1 + 1)])
        p.hole(s * P.LEDGE_FRONT_RIVETS[1][0], P.LEDGE_FRONT_RIVETS[1][1], P.WARN_RIVET_HOLE_D)
        if s > 0:
            for y in P.DOOR_LEAD_DOWN_Y.values():
                p.hole(P.DOOR_LEAD_X, y, P.DOOR_LEDGE_HOLE)
        else:
            p.hole(*P.TC_LEAD_AT, P.TC_LEDGE_HOLE)
        out.append(L.sheet_part(name, "bay", p, (0, 0, P.LEDGE_Z), X, Y, note="Riveted to the oven's side. Ground it. It closes the space beside the heat shield"))
    half, deep, flange = P.LEDGE_FRONT
    p = L.Sheet("crs_16ga", -half, half, y0, y0 + deep, "bay_ledge_front")
    p.flange("S", flange)
    for c in P.LEDGE_FRONT_RIVETS:
        p.hole(*c, P.WARN_RIVET_HOLE_D)
    out.append(L.sheet_part("bay_ledge_front", "bay", p, (0, 0, P.LEDGE_Z + P.T), X, Y, note="Riveted to the side ledges, behind the oven's lip"))
    return out


# ================================================================ hardware
def seals():
    """Soft silicone foam, drawn at its fitted size.

    Strips under the ledges and at the rear panel press on the heat shield. Others
    close the ends of the divider, its bend relief slits, and the notch around the
    capillary and the heater wires.
    """
    zs, zl, top = P.HEAT_SHIELD_Z, P.LEDGE_Z, P.WALL_TOP_Z
    rear, back, (nx, ny) = P.BODY_REAR_Y - P.SKIN_T, P.HEAT_SHIELD_Y[1], P.LEDGE_NOTCH
    y0, sx, lx = P.BODY_FRONT_Y + P.SKIN_T, P.HEAT_SHIELD_X[1], P.LEDGE_X
    wall, long = P.PANEL_DIVIDER_X, P.DIVIDER_X
    a, b, n0 = P.SHIELD_NOTCH
    foam = [L.box(s * lx, s * sx, y0, ny, zs, zl) for s in (-1, 1)]
    foam += [L.box(-lx, lx, y0, P.HEAT_SHIELD_Y[0] + 8.0, zs, zl + P.T),
             L.box(-nx, nx, ny, rear, zs, zl + 2.0),
             L.box(a + 1.5, b - 1.5, n0 + 1.5, rear, zs - 2.0, zs),
             # The divider: its top edge under the lip, its front edge and foot at the panel, and its rear end.
             L.box(wall - 1.0, wall + P.T + 1.0, P.PANEL_FLANGE + 0.6, y0, P.DIVIDER_TRIM_Z1, zl),
             L.box(wall - 1.0, wall + P.T + 1.0, P.PANEL_Y1, P.PANEL_DIVIDER_Y[0], P.PANEL_DIVIDER_Z0 + 0.5, P.DIVIDER_TRIM_Z1 - 1.0),
             L.box(wall - 1.2, wall + P.T + 1.2, P.PANEL_FLANGE + 0.2, P.TRAY_Y[0] - 1.1, P.BAY_FLOOR_Z, P.PANEL_DIVIDER_Z0 + 0.5),
             L.box(wall - 1.2, wall + P.T + 1.2, P.TRAY_Y[0] - 1.2, P.TRAY_Y[0], P.BAY_FLOOR_Z, P.TRAY_Z1),
             L.box(long - 2.5, long + P.T + 2.5, P.TRAY_Y[1], rear, P.BAY_FLOOR_Z, top),
             L.box(long - 2.5, long + P.T + 2.5, P.DIVIDER_Y1, P.TRAY_Y[1], P.TRAY_Z1, top),
             L.box(long - 2.5, long + P.T + 2.5, back, rear, top, zs)]
    # The inside of the panel's lower bend, which the strip at the panel must follow.
    yb, zb, ri = P.PANEL_Y1, P.PANEL_Z0 + P.T, P.R_IN
    bend = L.box(wall - 5, wall + 9, yb - 1, yb + ri, zb - 1, zb + ri).cut(L.cyl("x", (yb + ri, zb + ri), 2 * ri, (wall - 6, wall + 10)))
    # Silicone in the bend relief slits of the divider.
    deep, w = P.SETBACK + 0.5, P.T
    for x, spans, z in ((wall, (P.FRONT_FOOT_Y,), 0), (wall, (P.FRONT_TOP_Y,), 1), (long, P.LONG_SPANS, 0), (long, P.LONG_SPANS, 1)):
        z0, z1 = (top - deep, top) if z else (P.TRAY_Z1, P.TRAY_Z1 + deep)
        foam += [L.box(x, x + P.T, y, y + w, z0, z1) for a0, b0 in spans for y in (a0 - w, b0)]
    lip = L.box(-300, 300, rear - P.SKIN_T, rear + 1, P.BODY_Z0, P.BODY_Z0 + P.REAR_LIP_H)
    shape = L.fuse_all(foam)
    return L.cut_all(shape, [lip, bend, divider_trim(), notch_trim(), front_trim(), adapter_screws(), ledge_grommets(), L.tube_path(capillary_path(), P.CAPILLARY[0], 15.0)])


def front_trim():
    """Silicone edge trim on the front edge of the heat shield, above the emergency stop's wires."""
    y0, z0, z1 = P.HEAT_SHIELD_Y[0], P.WALL_TOP_Z, P.HEAT_SHIELD_Z
    x0, x1 = P.ESTOP_X - P.ESTOP_BODY[0] / 2 - 6.0, P.LEDGE_X - 0.5
    return L.box(x0, x1, y0 - 0.8, y0 + 5.0, z0 - 0.8, z1 + 0.8).cut(L.box(x0 - 1, x1 + 1, y0, y0 + 9, z0, z1))


def ledge_rivets():
    out = [rivet("x", c, s * P.BODY_W / 2, s * (SKIN_X - P.T)) for c in P.LEDGE_RIVETS for s in (-1, 1)]
    return Part.makeCompound(out + [rivet("z", c, P.LEDGE_Z, P.LEDGE_Z + 2 * P.T) for c in P.LEDGE_FRONT_RIVETS])


def ledge_grommets():
    """Grommets for the door switch leads, and a split plug around the thermocouple leads."""
    span = (P.LEDGE_Z, P.LEDGE_Z + P.T)
    out = [grommet("z", (P.DOOR_LEAD_X, y), P.DOOR_LEDGE_HOLE, P.DOOR_LEAD_D, span) for y in P.DOOR_LEAD_DOWN_Y.values()]
    plug = grommet("z", P.TC_LEAD_AT, P.TC_LEDGE_HOLE, 1.0, span)
    plug = L.fuse_all([plug, L.cyl("z", P.TC_LEAD_AT, 2.0, (span[0] - 1, span[1] + 1))])
    out.append(L.cut_all(plug, [L.cyl("z", c, 2.0, (span[0] - 3, span[1] + 3)) for c in tc_lead_centers()]))
    return Part.makeCompound(out)


def tray_studs():
    """Flush studs in the tray with their nuts: M4 at the feet and the SSR plate, and the M5 main ground stud."""
    z0, z1, out = P.BAY_FLOOR_Z, P.TRAY_Z1, []
    for centers, grip in ((P.WALL_STUDS, P.T), (P.SSR_PLATE_STUDS, P.SSR_PLATE[2])):
        for c in centers:
            seat = z1 + grip
            out.append(L.fuse_all([L.cyl("z", c, P.TRAY_STUD_HOLE_D, (z0, z1)), L.cyl("z", c, 4.0, (z1, seat + M4_NUT[1] + 1.0)),
                                   hexagon("z", c, M4_NUT[0], (seat, seat + M4_NUT[1]))]))
    c = P.MAIN_GROUND
    out.append(L.fuse_all([L.cyl("z", c, P.MAIN_GROUND_HOLE_D, (z0, z1 + 20.0)), hexagon("z", c, M5_NUT[0], (z1 + 1.0, z1 + 1.0 + M5_NUT[1])),
                           L.cyl("z", c, 10.0, (z1, z1 + 1.0)), hexagon("z", c, M5_NUT[0], (z1 + 9.0, z1 + 9.0 + M5_NUT[1]))]))
    return Part.makeCompound(out)


def tray_screws():
    """Low button heads under the oven floor. They go into clinch nuts in the tray and press it on the floor."""
    low = P.STRIP_Z0
    return Part.makeCompound([bolt("z", c, 4.0, M4_HEAD, low, P.TRAY_Z1 + M4_CLINCH[1] + 0.5) for c in P.TRAY_SCREWS])


def tray_nuts():
    z0, z1 = P.BAY_FLOOR_Z, P.TRAY_Z1
    return Part.makeCompound([L.fuse_all([L.cyl("z", c, P.M4_PEM, (z0, z1)), L.cyl("z", c, M4_CLINCH[0], (z1, z1 + M4_CLINCH[1]))]).cut(
        L.cyl("z", c, 4.0, (z0 - 1, z1 + 5))) for c in P.TRAY_SCREWS])


def shield_screws():
    z = P.HEAT_SHIELD_Z
    return Part.makeCompound([L.fuse_all([L.cyl("z", p, P.M4_HEAD_D, (z, z + P.M4_HEAD_H)), L.cyl("z", p, 4.0, (z - 8, z))]) for p in P.SHIELD_SCREWS])


def divider_screws():
    """Screws of the contactor, the DIN rail and the fans. Every nut is on the mains side."""
    out, front, left, right = [], P.DIVIDER_Y - P.T, P.DIVIDER_X, P.DIVIDER_X + P.T
    flange = P.CONTACTOR_BODY[2]
    for sx in (-1, 1):
        c = (P.CONTACTOR_AT[0] + sx * P.CONTACTOR_HOLES[0] / 2, P.CONTACTOR_AT[1])
        nut = P.DIVIDER_Y + flange
        out.append(bolt("y", c, 4.0, M4_HEAD, front, nut + M4_NUT[1] + 1.0, M4_NUT, nut))
    for z in RAIL_SCREW_Z:
        out.append(bolt("x", (P.BAY_ITEMS["safety_relay"]["pos"][1], z), 4.0, M4_HEAD, left, right + 1.0 + M4_NUT[1] + 0.5, M4_NUT, right + 1.0))
    half = P.BAY_FAN[2] / 2
    for y in P.BAY_FAN_Y:
        for sy, sz in FAN_CORNERS:
            nut = right + GUARD_T
            out.append(bolt("x", (y + sy * half, P.BAY_FAN_Z + sz * half), 4.0, M4_HEAD, left - P.BAY_FAN[1], nut + M4_NUT[1] + 1.0, M4_NUT, nut))
    return Part.makeCompound(out)


GUARD_T = 1.5


def fan_guards():
    """Wire guards on the mains side of the fan holes, so no wire can pass a fan."""
    x, half, out = P.DIVIDER_X + P.T, P.BAY_FAN[2] / 2, []
    span = (x, x + GUARD_T)
    for y in P.BAY_FAN_Y:
        c = (y, P.BAY_FAN_Z)
        rings = [L.cyl("x", c, 2 * r + 1.5, span).cut(L.cyl("x", c, 2 * r - 1.5, (x - 1, x + 3))) for r in (7.0, 12.0, 17.0)]
        bar = L.box(*span, y - half * math.sqrt(2), y + half * math.sqrt(2), c[1] - 0.75, c[1] + 0.75)
        bar.rotate(L.V(x, *c), L.V(1, 0, 0), 45)
        cross = L.box(*span, y - 17.0, y + 17.0, c[1] - 0.75, c[1] + 0.75)
        cross.rotate(L.V(x, *c), L.V(1, 0, 0), -45)
        eyes = [L.cyl("x", (y + sy * half, c[1] + sz * half), 7.0, span) for sy, sz in FAN_CORNERS]
        guard = L.fuse_all(rings + [bar, cross] + eyes)
        out.append(L.cut_all(guard, [L.cyl("x", (y + sy * half, c[1] + sz * half), 4.3, (x - 1, x + 3)) for sy, sz in FAN_CORNERS]))
    return Part.makeCompound(out)


def divider_trim():
    """Rubber edge trim on the front part of the divider's top edge."""
    x, y0, y1 = P.PANEL_DIVIDER_X, P.PANEL_DIVIDER_Y[0], P.HEAT_SHIELD_Y[0] - 0.5
    return L.box(x - 1.0, x + P.T + 1.0, y0, y1, P.WALL_TOP_Z - 4.0, P.DIVIDER_TRIM_Z1).cut(
        L.box(x, x + P.T, y0 - 1, y1 + 1, P.WALL_TOP_Z - 5.0, P.WALL_TOP_Z))


def notch_trim():
    """Silicone edge trim in the heat shield's rear notch."""
    x0, x1, y0 = P.SHIELD_NOTCH
    z0, z1, y1 = P.HEAT_SHIELD_Z - P.SHIELD_T, P.HEAT_SHIELD_Z, P.HEAT_SHIELD_Y[1]
    sheet = L.box(x0 - 9, x1 + 9, y0 - 9, y1 + 9, z0, z1).cut(L.box(x0, x1, y0, y1 + 9, z0 - 1, z1 + 1))
    return L.box(x0 - 3, x1 + 3, y0 - 3, y1, z0 - 1, z1 + 1).cut(L.box(x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 + 1, z0 - 2, z1 + 2)).cut(sheet)


def grommet(axis, center, hole, bore, span):
    a, b = min(span), max(span)
    ring = L.fuse_all([L.cyl(axis, center, hole, (a - 1, b + 1)), L.cyl(axis, center, hole + 3, (a - 1, a)), L.cyl(axis, center, hole + 3, (b, b + 1))])
    return ring.cut(L.cyl(axis, center, bore, (a - 3, b + 3)))


def grommets():
    out = []
    for name, wall, y, z, d in P.DIVIDER_GROMMETS:
        x = P.PANEL_DIVIDER_X if wall == "front" else P.DIVIDER_X
        out.append(grommet("x", (y, z), d, d - 2.0, (x, x + P.T)))
    return Part.makeCompound(out)


def door_lead_grommets():
    out = [grommet("x", (P.DOOR_LEAD_Y, z), P.DOOR_LEAD_HOLE, P.DOOR_LEAD_D, (SKIN_X, P.BODY_W / 2)) for z in P.DOOR_LEAD_Z.values()]
    x = P.DS_BARRIER_X - P.T / 2
    out.append(grommet("x", (P.DOOR_LEAD_Y, P.DOOR_LEAD_Z["door_lead_lv"]), P.DOOR_LEAD_HOLE, P.DOOR_LEAD_D, (x, x + P.T)))
    return Part.makeCompound(out)


def grille_rivets():
    return Part.makeCompound([rivet("x", c, P.BODY_W / 2, SKIN_X - P.T) for c in P.EXHAUST_RIVETS])


def adapter_screws():
    """M3 button heads into rivet nuts in the CO-14's rear panel."""
    (d, ln), y = P.M3_RIVNUT, P.BODY_REAR_Y
    return Part.makeCompound([L.fuse_all([bolt("y", c, 3.0, (5.7, 1.65), y + P.T, y - ln + 1.0), L.cyl("y", c, d, (y - ln, y))])
                              for q in P.ADAPTER_SCREWS.values() for c in q])


def build():
    def add(name, shape, material, **k):
        parts.append(L.part(name, "bay", shape, material, "bought", **k))

    parts = [tray(), divider(), *legs(), heat_shield(), exhaust_grille(), *rear_adapters(), *ledges()]
    add("tray_studs", tray_studs(), "zinc_steel", note="PEM FH flush studs. The M5 stud is the main protective earth point")
    add("tray_screws", tray_screws(), "zinc_steel", note="M4 button heads, 2.4 high, under the oven floor")
    add("tray_nuts", tray_nuts(), "zinc_steel", note="M4 clinch nuts in the tray")
    add("heat_shield_screws", shield_screws(), "stainless_rod")
    add("divider_screws", divider_screws(), "zinc_steel", note="They hold the contactor, the relay's DIN rail and the fans to the divider")
    add("fan_guards", fan_guards(), "zinc_steel", note="They keep mains wires out of the low-voltage side")
    add("divider_trim", divider_trim(), "rubber_black", note="Closes the gap between the divider and the panel's top flange")
    add("shield_notch_trim", notch_trim(), "silicone_black")
    add("shield_front_trim", front_trim(), "silicone_black", note="Covers the bare edge above the emergency stop's wires")
    add("bay_seals", seals(), "silicone_black", note="Closed-cell silicone foam, rated 200 C. It keeps hot air out of the bay. Bond the ledge strips to the ledges and the others to the unit")
    add("ledge_rivets", ledge_rivets(), "stainless_rod", note="1/8 inch blind rivets")
    add("ledge_grommets", ledge_grommets(), "silicone_black", note="Heat-rated. The plug for the thermocouple leads is split, because their connectors must pass the hole")
    add("bay_grommets", grommets(), "silicone_black", note="In the divider")
    add("door_lead_grommets", door_lead_grommets(), "silicone_black", note="Heat-rated grommets in the oven's side and the switch barrier")
    add("grille_rivets", grille_rivets(), "stainless_rod", note="Four 1/8 inch blind rivets")
    add("adapter_screws", adapter_screws(), "zinc_steel", note="M3, into rivet nuts in the rear panel")
    return parts
