"""The Avantco CO-14 oven, with the cuts that the conversion needs.

The oven is not in hand. Its shape comes from the maker's drawing, photos and
guesses. params.py holds the sizes and their sources. The constants below shape
single parts. They are guesses from photos unless a comment says otherwise.

build() returns the parts with the door closed. open_door() turns the door
parts about the hinge axis in params.py. Each door part also carries a "pose" entry, so the
renderer can open the door without FreeCAD.

Build and test:
    NUFLOW_MODULES=oven freecadcmd build_all.py
    freecadcmd test_oven.py
"""
import math

import FreeCAD as App
import Part

import lib as L
import params as P

V = App.Vector

# ---- door
DOOR_AXIS = (P.HINGE_Y, P.HINGE_Z)       # Y, Z
DOOR_OPEN_DEG = P.DOOR_OPEN_DEG
DOOR_EDGE_R = 2.5
DOOR_BOTTOM = P.DOOR_BOTTOM
BORDER_LAP = 4.0                        # the black border covers the door face by this much
BORDER_PROUD = 2.0
GLASS_LAP = 6.0                         # each pane extends past its opening by this much
HANDLE_PIECES = 40
HINGE_PLATE = (42.0, 5.5, 1.2)          # width, height, thickness

# ---- body
SKIN_R = 2.0                            # outside radius of the top edges
REAR_BORDER = 12.0                      # skin visible around the rear panel
GASKET_W = 12.0
SLOT_FILL = 0.81                        # rear vent slot length over its pitch
REAR_SLOT_H = 4.0
TOP_VENT_DOWN = 46.0                    # body top to the top vent's center
CORD_HOLES = ((-172.0, 22.0), (-140.0, 14.0))   # X and diameter of the original rear openings
CORD_HOLE_Z = P.BODY_Z0 + 36.0

# ---- behind the chamber
HOUSING_D = P.ELEMENT_D + 20.0
HOUSING_T = 0.8
FAN_WHEEL_Y0 = P.CHAMBER_Y1 + 8.0
HOUSING_Y1 = max(FAN_WHEEL_Y0 + P.FAN_WHEEL_T + 4.0, max(P.ELEMENT_YS) + P.ELEMENT_WIRE_D / 2 + 5.0)
SHAFT_D = 8.0
ELEMENT_GAP_DEG = -35.0                 # direction of the element's leads. 0 is +X and 90 is up

# ---- hardware
M5_HEAD = (9.5, 2.75)
ALONG = {"+x": V(1, 0, 0), "-x": V(-1, 0, 0), "+y": V(0, 1, 0), "-y": V(0, -1, 0),
         "+z": V(0, 0, 1), "-z": V(0, 0, -1)}

W2 = P.BODY_W / 2
IN2 = W2 - P.SKIN_T                     # inner face of the oven's side skin
LINER_W = P.CHAMBER_W + 2 * P.CHAMBER_T
LINER_H = P.CHAMBER_H + 2 * P.CHAMBER_T
LINER_R = 6.0

OVERLAP_OK = []                         # no part of this module may overlap another


# ------------------------------------------------------------------ helpers

def fillet(shape, r, pick):
    """Round every edge that pick(edge bounding box) accepts."""
    edges = [e for e in shape.Edges if pick(e.BoundBox)]
    if not edges:
        raise ValueError("no edge to round")
    return shape.makeFillet(r, edges)


def screw(at, out, shank_d, shank_l, head_d, head_h, drive="hex"):
    """A domed screw. at is on the face under the head, and out points away from the work."""
    big = (head_d ** 2 / 4 + head_h ** 2) / (2 * head_h)
    head = Part.makeSphere(big, V(0, 0, head_h - big)).common(L.cyl("z", (0, 0), 2 * head_d, (0, head_h)))
    if drive == "hex":
        a = head_d * 0.17
        tool = L.prism("z", [(a * math.cos(k * math.pi / 3), a * math.sin(k * math.pi / 3)) for k in range(6)],
                       (head_h * 0.35, head_h + 1))
    else:
        a, b = head_d * 0.27, head_d * 0.06
        tool = L.fuse_all([L.box(-a, a, -b, b, head_h * 0.45, head_h + 1),
                           L.box(-b, b, -a, a, head_h * 0.45, head_h + 1)])
    out_shape = head.cut(tool)
    if shank_l:
        out_shape = L.fuse_all([out_shape, L.cyl("z", (0, 0), shank_d, (-shank_l, 0))])
    out_shape.Placement = App.Placement(V(*at), App.Rotation(V(0, 0, 1), ALONG[out]))
    return out_shape


def ring_arc(radius, d, a0, a1, y):
    """Part of a ring around the fan axis, from angle a0 to a1 in degrees."""
    a = math.radians(a0)
    radial = V(math.cos(a), 0, math.sin(a))
    center = V(P.FAN_X, y, P.FAN_Z)
    start = center + radial * radius
    face = Part.Face(Part.Wire(Part.makeCircle(d / 2, start, V(-radial.z, 0, radial.x))))
    return L._solid(face.revolve(center, V(0, -1, 0), a1 - a0))


def grille_cutters(d, span):
    """The curved slots of the round fan grille."""
    r0, r1 = P.FAN_HUB_D / 2, d / 2
    pitch = (r1 - r0) / P.GRILLE_RINGS
    half = P.GRILLE_RIB_W / 2
    out = []
    ribs = [L.box(0, d, -half, half, -1, 1) for _ in range(int(P.GRILLE_RIBS))]
    for i, rib in enumerate(ribs):
        rib.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 * i / P.GRILLE_RIBS)
    for i in range(int(P.GRILLE_RINGS)):
        a = r0 + i * pitch + pitch * P.GRILLE_SLOT[0]
        b = a + pitch * P.GRILLE_SLOT[1]
        ring = L.cyl("z", (0, 0), 2 * b, (-1, 1)).cut(L.cyl("z", (0, 0), 2 * a, (-2, 2)))
        out += ring.cut(Part.makeCompound(ribs)).Solids
    slots = Part.makeCompound(out)
    slots.Placement = App.Placement(V(P.FAN_X, sum(span) / 2, P.FAN_Z), App.Rotation(V(1, 0, 0), 90))
    return slots


def vent_grid(cx, cz, spec, span):
    """Horizontal slots. spec is the overall width and height, the columns and the rows."""
    w, h, cols, rows = spec
    pitch = w / (cols - 1 + SLOT_FILL)
    row = (h - REAR_SLOT_H) / (rows - 1)
    return [L.slot("y", (cx + (i - (cols - 1) / 2) * pitch, cz + (j - (rows - 1) / 2) * row),
                   pitch * SLOT_FILL, REAR_SLOT_H, span) for i in range(cols) for j in range(rows)]


# ------------------------------------------------------------------ body

def body():
    t = P.SKIN_T
    y0, y1 = P.BODY_FRONT_Y, P.BODY_REAR_Y
    skin_y1 = y1 - t                    # the rear panel lies on the skin's rear flange
    r = SKIN_R

    def tunnel(inset, ya, yb):
        s = L.box(-W2 + inset, W2 - inset, ya, yb, P.BODY_Z0 - 5, P.BODY_Z1 - inset)
        return fillet(s, r - inset, lambda b: b.XLength < 1e-3 and b.ZLength < 1e-3 and b.ZMin > P.BODY_Z0)

    skin = tunnel(0, y0, skin_y1).cut(tunnel(t, y0 - 1, skin_y1 - t))
    skin = skin.common(L.box(-W2, W2, 0, y1, P.BODY_Z0, P.BODY_Z1))
    panel_w = P.BODY_W - 2 * REAR_BORDER
    panel_z = (P.BODY_Z0 + 3.0, P.BODY_Z1 - REAR_BORDER)
    skin = skin.cut(L.box(-IN2 + 20, IN2 - 20, skin_y1 - 2 * t, y1, P.BODY_Z0 - 1, P.BODY_Z1 - 20))
    side_holes = [L.cyl("x", (P.PANEL_MOUNT_SCREW_Y, z), P.M3_CLEAR, (-W2 - 1, W2 + 1))
                  for z in P.PANEL_MOUNT_SCREW_Z]
    skin = L.fuse_all([skin] + [L.box(s * IN2, s * W2, 0, y0, P.BODY_Z0, P.STRIP_Z1) for s in (-1, 1)])
    side_holes += [L.cyl("x", c, P.M4_RIVNUT[0], (IN2 - 1, W2 + 1)) for c in P.DS_EAR_SCREWS + P.DS_LEG_SCREWS]
    side_holes += [L.cyl("x", (P.DOOR_LEAD_Y, z), P.DOOR_LEAD_HOLE, (IN2 - 1, W2 + 1)) for z in P.DOOR_LEAD_Z.values()]
    side_holes += [L.cyl("x", c, P.WARN_RIVET_HOLE_D, (IN2 - 1, W2 + 1)) for c in P.EXHAUST_RIVETS]
    side_holes.append(L.box(IN2 - 1, W2 + 1, *P.EXHAUST_WINDOW))
    side_holes += [L.cyl("x", c, P.WARN_RIVET_HOLE_D, (s * (IN2 - 1), s * (W2 + 1))) for c in P.LEDGE_RIVETS for s in (-1, 1)]
    skin = L.cut_all(skin, side_holes)

    floor = L.fuse_all([
        L.box(-IN2, IN2, 0, skin_y1 - t, P.BODY_Z0, P.BODY_Z0 + t),
        L.box(-IN2 + 20.5, IN2 - 20.5, skin_y1 - t, skin_y1, P.BODY_Z0, P.BODY_Z0 + P.REAR_LIP_H)])
    span = (P.BODY_Z0 - 1, P.BODY_Z0 + 2)
    wx0, wx1, wy0, wy1 = P.INTAKE_WINDOW
    floor = L.cut_all(floor, [L.box(wx0, wx1, wy0, wy1, *span)]
                      + [L.cyl("z", c, P.M5_CLEAR, span) for c in P.OVEN_FEET]
                      + [L.cyl("z", c, P.M4_CLEAR, span) for c in P.TRAY_SCREWS]
                      + [L.box(a, b, skin_y1 - t - 1, skin_y1 + 1, P.LIP_NOTCH_Z, P.BODY_Z0 + P.REAR_LIP_H + 1) for a, b in P.LIP_NOTCHES]
                      + [L.cyl("y", c, P.M3_RIVNUT[0], (skin_y1 - t - 1, skin_y1 + 1)) for q in P.ADAPTER_SCREWS.values() for c in q])

    # The frame continues down behind the lip and closes it.
    zc, h = (P.LIP_Z0 + P.BODY_Z1 - t) / 2, P.BODY_Z1 - t - P.LIP_Z0
    frame = L.rrect("y", (0, zc), 2 * IN2, h, r, (y0, y0 + t)).cut(
        L.rrect("y", (0, P.CHAMBER_ZC), LINER_W, LINER_H, LINER_R, (y0 - 1, y0 + t + 1)))
    frame = L.cut_all(frame, [L.cyl("y", c, P.M4_RIVNUT[0], (y0 - 1, y0 + t + 1)) for c in P.DOOR_STOPS])

    lip = fillet(L.box(-W2, W2, 0, y0, P.LIP_Z0, P.LIP_Z1), 1.5,
                 lambda b: b.YLength < 1e-3 and b.ZLength < 1e-3 and b.YMax < 1)
    lip = lip.cut(L.box(-IN2, IN2, t, y0 + 1, P.LIP_Z0 + t, P.LIP_Z1 - t))

    zmid = sum(panel_z) / 2
    rear = L.rrect("y", (0, zmid), panel_w, panel_z[1] - panel_z[0], 8.0, (skin_y1, y1))
    span = (skin_y1 - 1, y1 + 1)
    rear = L.cut_all(rear, vent_grid(P.FAN_X, P.FAN_Z, P.REAR_MOTOR_VENT, span)
                     + vent_grid(0, P.BODY_Z1 - TOP_VENT_DOWN, P.REAR_TOP_VENT, span)
                     + [L.cyl("y", (x, CORD_HOLE_Z), d, span) for x, d in CORD_HOLES]
                     + [L.box(x0, x1, *span, z0, z1) for a in P.ADAPTERS.values() for x0, x1, z0, z1 in a["openings"]]
                     + [L.cyl("y", c, P.M3_RIVNUT[0], span) for q in P.ADAPTER_SCREWS.values() for c in q]
                     + [L.cyl("y", (x, z), d, span) for _, sheet, kind, x, z, d in P.REAR_CUTS if sheet == "oven_rear_panel"])

    px, pz0, pz1 = panel_w / 2 - 8, panel_z[0] + 8, panel_z[1] - 8
    spots = [(s * px, z) for s in (-1, 1) for z in (pz0, pz0 + 28, zmid, pz1 - 20, pz1)]
    spots += [(0, pz1), (0, pz0 + 45)]
    screws = [screw((x, y1, z), "+y", 4, 0, 7.5, 2.2, "cross") for x, z in spots]
    screws += [screw((s * (W2 - 14), 0, (P.LIP_Z0 + P.LIP_Z1) / 2 - 1), "-y", 3, 0, 5.0, 1.5, "cross")
               for s in (-1, 1)]
    mounts = [screw((s * W2, P.PANEL_MOUNT_SCREW_Y, z), "+x" if s > 0 else "-x", 3, 7, 5.7, 1.65)
              for s in (-1, 1) for z in P.PANEL_MOUNT_SCREW_Z]

    feet = [L.cone("z", (x, y), P.FOOT_D * 0.85, P.FOOT_D, (0, P.FOOT_H)).cut(
        L.cyl("z", (x, y), P.M5_CLEAR, (-1, P.FOOT_H + 1))) for x, y in P.OVEN_FEET]
    bolts = [screw((x, y, P.BODY_Z0 + t), "+z", 5, P.FOOT_H - 4.0, *M5_HEAD) for x, y in P.OVEN_FEET]     # head inside the oven

    def add(name, shape, material, **k):
        return L.part(name, "body", shape, material, "oven", **k)

    return [
        add("oven_skin", skin, "stainless_brushed"),
        add("oven_floor", floor, "stainless_brushed"),
        add("oven_front_frame", frame, "stainless_brushed"),
        add("oven_lip", lip, "stainless_brushed"),
        add("oven_rear_panel", rear, "aluminized", note="The original panel, with new openings. Its vents and original holes are estimates from a photo"),
        add("oven_rear_bumpers", bumpers(), "stainless_brushed"),
        add("oven_screws", Part.makeCompound(screws), "stainless_rod", note="Heads only"),
        add("oven_feet", Part.makeCompound(feet), "rubber_black"),
        add("oven_foot_bolts", Part.makeCompound(bolts), "zinc_steel", note="Guess. The heads must be low, because the tray passes between them"),
        L.part("panel_mount_screws", "body", Part.makeCompound(mounts), "stainless_rod", "bought",
               note="Four M3 button head screws through the oven sides into the panel brackets"),
    ]


def bumpers():
    """Two spacers on the rear panel. Each is a bracket with an open box on its end."""
    w, h, proj, spacing = P.REAR_BUMPER
    t, y, z0 = 1.5, P.BODY_REAR_Y, P.BODY_Z0 + 5.0
    out = []
    for s in (-1, 1):
        x = P.FAN_X + s * spacing / 2
        inner = w / 2 - t
        arm = [L.box(x + k * inner, x + k * (inner - t), y, y + proj * 0.6, z0 + 6, z0 + h + 8) for k in (-1, 1)]
        tabs = [L.rrect("y", (x + k * (inner - t / 2 + 7), z0 + h / 2 + 7), 14 + t, h - 6, 4, (y, y + t))
                .cut(L.box(x - inner + t, x + inner - t, y - 1, y + 5, z0, z0 + 80)) for k in (-1, 1)]
        web = L.box(x - inner, x + inner, y, y + t, z0 + 6, z0 + h + 8)
        end = L.box(x - w / 2, x + w / 2, y + proj * 0.3, y + proj, z0, z0 + h).cut(
            L.box(x - w / 2 + t, x + w / 2 - t, y, y + proj - t, z0 - 1, z0 + h + 1))
        corner = L.prism("x", [(y + proj * 0.3 - 1, z0 - 1), (y + proj * 0.3 - 1, z0 + h * 0.55),
                               (y + proj * 0.3 + 11, z0 - 1)], (x - w, x + w))
        rivets = [L.cyl("x", (y + proj * 0.45, z0 + h * 0.6), 5, (x + k * w / 2, x + k * (w / 2 + 1.5)))
                  for k in (-1, 1)]
        out.append(L.fuse_all([web, *arm, *tabs, end.cut(corner), *rivets]))
    return Part.makeCompound(out)


# ------------------------------------------------------------------ chamber

def chamber():
    y0, y1, t, zc = P.CHAMBER_Y0, P.CHAMBER_Y1, P.CHAMBER_T, P.CHAMBER_ZC
    port = L.cyl("x", P.TC_PORT[1:], P.TC_PORT_D, (-W2 + 5, -P.CHAMBER_XR + 5))
    liner = L.rrect("y", (0, zc), LINER_W, LINER_H, LINER_R, (y0, y1)).cut(
        L.rrect("y", (0, zc), P.CHAMBER_W, P.CHAMBER_H, LINER_R - t, (y0 - 1, y1 + 1))).cut(port)
    wool = L.rrect("y", (0, zc), LINER_W + 2 * P.INSUL_T, LINER_H + 2 * P.INSUL_T, LINER_R + 4,
                   (y0 + P.SKIN_T, y1)).cut(
        L.rrect("y", (0, zc), LINER_W, LINER_H, LINER_R, (y0 - 1, y1 + 1))).cut(port)

    # The rivet of the thermocouple clip sets inside the insulation.
    liner = liner.cut(L.cyl("x", P.TC_CLIP_RIVET, P.WARN_RIVET_HOLE_D, (-P.CHAMBER_XR - t - 1, -P.CHAMBER_XR + 1)))
    wool = wool.cut(L.cyl("x", P.TC_CLIP_RIVET, P.WARN_RIVET_BLIND[0] + 1.0,
                          (-P.CHAMBER_XR - t - P.CLIP_RIVET_BLIND - 1.0, -P.CHAMBER_XR)))

    span = (y1 - 1, y1 + t + 1)
    holes = [L.cyl("y", c, P.WARN_RIVET_HOLE_D, span) for c in P.BULB_CLIP_RIVETS]
    holes += [L.cyl("y", c, P.M4_CLEAR, span) for c in P.BAFFLE_STANDOFFS]
    holes.append(L.cyl("y", (P.BULB_PORT[0], P.BULB_PORT[2]), P.BULB[0] + 2.0, span))
    tab_r = HOUSING_D / 2 + 6.0
    tab_at = [(P.FAN_X + sx * tab_r * math.sqrt(0.5), P.FAN_Z + sz * tab_r * math.sqrt(0.5))
              for sx in (-1, 1) for sz in (-1, 1)]
    wall = L.rrect("y", (0, zc), LINER_W, LINER_H, LINER_R, (y1, y1 + t))
    wall = L.cut_all(wall, holes).cut(grille_cutters(P.FAN_GRILLE_D, span))
    wall_screws = [screw((x, y1, z), "-y", 4, 0, 7.5, 2.2, "cross") for x, z in tab_at]

    hy0 = y1 + t
    lead_d = P.ELEMENT_WIRE_D + 1.5
    element, leads = heating_element()
    housing = L.cyl("y", (P.FAN_X, P.FAN_Z), HOUSING_D, (hy0, HOUSING_Y1)).cut(
        L.cyl("y", (P.FAN_X, P.FAN_Z), HOUSING_D - 2 * HOUSING_T, (hy0 - 1, HOUSING_Y1 - HOUSING_T)))
    tabs = [L.cyl("y", c, 14, (hy0, hy0 + HOUSING_T)).cut(
        L.cyl("y", (P.FAN_X, P.FAN_Z), HOUSING_D - HOUSING_T, (hy0 - 1, hy0 + 2))) for c in tab_at]
    housing = L.cut_all(L.fuse_all([housing] + tabs),
                        [L.cyl("y", c, lead_d, (HOUSING_Y1 - 3, HOUSING_Y1 + 3)) for c in leads]
                        + [L.cyl("y", (P.FAN_X, P.FAN_Z), SHAFT_D + 4, (HOUSING_Y1 - 3, HOUSING_Y1 + 3))])

    wy0, wy1 = FAN_WHEEL_Y0, FAN_WHEEL_Y0 + P.FAN_WHEEL_T
    c = (P.FAN_X, P.FAN_Z)
    blades = []
    for i in range(16):
        b = L.box(P.FAN_X + 24, P.FAN_X + P.FAN_WHEEL_D / 2 - 0.5, wy0, wy1 - 1, P.FAN_Z - 0.5, P.FAN_Z + 0.5)
        b.rotate(V(P.FAN_X + 24, 0, P.FAN_Z), V(0, 1, 0), 25)       # the blades lean back
        b = b.common(L.cyl("y", c, P.FAN_WHEEL_D, (wy0, wy1)))
        b.rotate(V(P.FAN_X, 0, P.FAN_Z), V(0, 1, 0), 22.5 * i)
        blades.append(b)
    wheel = L.fuse_all([L.cyl("y", c, P.FAN_WHEEL_D, (wy1 - 1.2, wy1)), L.cyl("y", c, 18, (wy0 + 6, wy1))] + blades)
    wheel = wheel.cut(L.cyl("y", c, SHAFT_D, (wy0 - 1, wy1 + 1)))
    motor = L.fuse_all([
        fillet(L.cyl("y", c, P.MOTOR_D, (HOUSING_Y1, HOUSING_Y1 + P.MOTOR_L)), 3, lambda b: b.YMin > HOUSING_Y1 + 1),
        L.cyl("y", c, SHAFT_D, (wy0 + 2, HOUSING_Y1 + 1)),
        L.rrect("y", c, P.MOTOR_D + 30, 16, 8, (HOUSING_Y1, HOUSING_Y1 + 2))])

    def add(name, shape, material, **k):
        return L.part(name, "chamber", shape, material, "oven", **k)

    return [
        add("chamber_liner", liner, "aluminized"),
        add("chamber_rear_wall", wall, "aluminized", note="Grille pattern follows a photo"),
        add("chamber_insulation", wool, "insulation"),
        add("chamber_screws", Part.makeCompound(wall_screws), "stainless_rod", note="Heads only"),
        add("rack_guides", rack_guides(), "stainless_rod"),
        add("fan_housing", housing, "aluminized", note="Guess. It closes the space around the fan and element"),
        add("fan_wheel", wheel, "aluminized"),
        add("fan_motor", motor, "zinc_steel"),
        add("heating_element", element, "element_sheath"),
    ]


def rack_guides():
    """Wire guides on both sides. Each side is three rods on two uprights."""
    d = P.RACK_WIRE_D
    xw, xg = P.CHAMBER_XR - d / 2, P.CHAMBER_XR - P.RACK_GUIDE_IN + d / 2
    yf, yr = P.CHAMBER_Y0 + 12.0, P.CHAMBER_Y1 - 16.0
    out = []
    for s in (-1, 1):
        rods = [L.cyl("z", (s * xw, y), d, (P.RACK_Z[0] - 14, P.RACK_Z[-1] + 10)) for y in (yf, yr)]
        for top in P.RACK_Z:
            z = top - d / 2
            rods.append(L.tube_path([(s * xw, yf, z), (s * xg, yf, z), (s * xg, yr, z), (s * xw, yr, z)], d, d * 0.7))
        out.append(L.fuse_all(rods))
    return Part.makeCompound(out)


def heating_element():
    """Rings joined by U-turns, with both leads toward the rear. Returns the shape and the leads' X, Z."""
    r, d, g = P.ELEMENT_D / 2, P.ELEMENT_WIRE_D, ELEMENT_GAP_DEG
    ys = P.ELEMENT_YS
    n, high = len(ys), g + 340.0
    bend = 9.0
    solids, leads = [], []

    def frame(a):
        a = math.radians(a)
        radial = V(math.cos(a), 0, math.sin(a))
        return radial, V(-radial.z, 0, radial.x)            # radial, and the direction of rising angle

    def arc(a, y, sign, axis_y, sweep):
        """A bend that leaves the ring end at angle a and turns toward the rear."""
        radial, tangent = frame(a)
        p = V(P.FAN_X, y, P.FAN_Z) + radial * r
        face = Part.Face(Part.Wire(Part.makeCircle(d / 2, p, tangent)))
        center = p + V(0, axis_y, 0)
        turn = (tangent * sign).cross(V(0, 1, 0))
        solids.append(L._solid(face.revolve(center, turn, sweep)))
        return p + tangent * (sign * axis_y) + V(0, axis_y, 0)

    for i, y in enumerate(ys):
        low = g + (4.0 if i == 0 else 16.0)
        solids.append(ring_arc(r, d, low, high, y))
        if i < n - 1:                                       # U-turn to the next ring
            at, sign = (high, 1) if i % 2 == 0 else (g + 16.0, -1)
            arc(at, y, sign, (ys[i + 1] - y) / 2, 180)
        ends = ([(low, -1)] if i == 0 else []) + (
            [(high, 1) if i % 2 == 0 else (low, -1)] if i == n - 1 else [])
        for at, sign in ends:
            q = arc(at, y, sign, bend, 90)
            solids.append(L.cyl("y", (q.x, q.z), d, (q.y, HOUSING_Y1 + 14)))
            solids.append(L.cyl("y", (q.x, q.z), 3.0, (HOUSING_Y1 + 14, HOUSING_Y1 + 24)))
            leads.append((q.x, q.z))
    return L.fuse_all(solids), leads


# ------------------------------------------------------------------ door

def door():
    t, dt = P.SKIN_T, P.DOOR_T
    zmid, h = (DOOR_BOTTOM + P.DOOR_Z1) / 2, P.DOOR_Z1 - DOOR_BOTTOM
    win = (0, P.WINDOW_ZC)
    clear_r = max(4.0, P.WINDOW_R - (P.WINDOW_W - P.GLASS_W) / 2)
    open_w, open_h, open_r = (P.WINDOW_W - 2 * BORDER_LAP, P.WINDOW_H - 2 * BORDER_LAP, P.WINDOW_R - BORDER_LAP)

    def block(inset):
        r = DOOR_EDGE_R - inset
        s = L.rrect("y", (0, zmid), P.DOOR_W - 2 * inset, h - 2 * inset, r, (inset, dt - inset))
        return fillet(s, r * 0.95, lambda b: b.YMax < inset + 1e-3)

    shell = block(0).cut(block(t))
    shell = shell.cut(L.rrect("y", win, open_w, open_h, open_r, (-1, t + 1)))
    shell = shell.cut(L.rrect("y", win, P.GLASS_W, P.GLASS_H, clear_r, (dt - t - 1, dt + 1)))
    sw, sl, pitch = P.DOOR_SLOT
    yc = dt / 2
    slots = [L.slot("z", ((i - (P.DOOR_SLOT_N - 1) / 2) * pitch, yc), sw, sl, (P.DOOR_Z1 - 2, P.DOOR_Z1 + 1))
             for i in range(int(P.DOOR_SLOT_N))]
    slots += [L.slot("x", (yc, z), sl, sw, (s * (W2 - 2), s * (W2 + 1))) for z in P.DOOR_SIDE_SLOT_Z for s in (-1, 1)]
    rivet_nuts = [L.cyl("x", c, P.M4_RIVNUT[0], (W2 - 2, W2 + 1)) for c in P.STRIKER_SCREWS]
    plate_holes = [L.cyl("y", c, P.WARN_RIVET_HOLE_D, (-1, t + 1)) for c in P.WARN_RIVETS]
    shell = L.cut_all(shell, slots + rivet_nuts + plate_holes)

    # Pane positions, front to rear: border, outer pane, spacer, inner pane, door back.
    g0 = t + 1.2
    outer = L.rrect("y", win, open_w + 2 * GLASS_LAP, open_h + 2 * GLASS_LAP, open_r, (g0, g0 + P.GLASS_T))
    i1 = dt - t
    inner = L.rrect("y", win, P.GLASS_W + 2 * GLASS_LAP, P.GLASS_H + 2 * GLASS_LAP, clear_r + 2, (i1 - P.GLASS_T, i1))
    spacer = L.rrect("y", win, P.GLASS_W + 6, P.GLASS_H + 6, clear_r + 3, (g0 + P.GLASS_T, i1 - P.GLASS_T)).cut(
        L.rrect("y", win, P.GLASS_W + 4, P.GLASS_H + 4, clear_r + 2, (0, dt)))
    lap = fillet(L.rrect("y", win, P.WINDOW_W, P.WINDOW_H, P.WINDOW_R, (-BORDER_PROUD, 0)), 1.4,
                 lambda b: b.YMax < -BORDER_PROUD + 1e-3)
    border = L.fuse_all([lap, L.rrect("y", win, open_w, open_h, open_r, (0, g0))]).cut(
        L.rrect("y", win, P.GLASS_W, P.GLASS_H, clear_r, (-9, 9)))
    border = fillet(border, 0.8, lambda b: b.YMax < -BORDER_PROUD + 1e-3
                    and b.XMax < P.GLASS_W / 2 + 0.1 and b.XMin > -P.GLASS_W / 2 - 0.1
                    and b.ZMax < win[1] + P.GLASS_H / 2 + 0.1 and b.ZMin > win[1] - P.GLASS_H / 2 - 0.1)

    gy = (dt, P.BODY_FRONT_Y)
    gasket = L.rrect("y", (0, P.CHAMBER_ZC), LINER_W + 2 * GASKET_W, LINER_H + 2 * GASKET_W, LINER_R + 8, gy)
    gasket = gasket.cut(L.rrect("y", (0, P.CHAMBER_ZC), LINER_W, LINER_H, LINER_R, (gy[0] - 1, gy[1] + 1)))
    gasket = fillet(gasket, 3.0, lambda b: b.YMax < dt + 1e-3)

    hw, hh, ht = HINGE_PLATE
    hinges = []
    for s in (-1, 1):
        x = s * (W2 - DOOR_EDGE_R - hw / 2)
        z = DOOR_BOTTOM + DOOR_EDGE_R + hh / 2
        plate = L.rrect("y", (x, z), hw, hh, 2.4, (-ht, 0))
        hinges.append(fillet(plate, 0.5, lambda b: b.YMax < -ht + 1e-3))

    pose = L.door_pose()

    def add(name, shape, material, **k):
        return L.part(name, "door", shape, material, "oven", pose=pose, **k)

    return [
        add("door_shell", shell, "stainless_brushed"),
        add("door_window_border", border, "silicone_black"),
        add("door_glass_outer", outer, "glass_clear"),
        add("door_glass_inner", inner, "glass_clear"),
        add("door_glass_spacer", spacer, "aluminized", note="Channel between the panes. It hides the door's inside"),
        L.part("door_gasket", "body", gasket, "silicone_black", "oven",
               note="On the body, as the open-door photo shows. It stays put when the door opens"),
        add("door_handle", handle(), "stainless_brushed"),
        add("door_hinges", Part.makeCompound(hinges), "stainless_rod",
            note="Visible plates only. The real spring hinges are not modeled"),
    ]


def handle():
    """The full-width bow: the space between two arcs, with round ends in the front view."""
    w2, inner_w2 = P.HANDLE_W / 2, P.HANDLE_W / 2 - 35.0        # the inner arc's end, from the drawing
    top, low = -P.HANDLE_PROJ, -(P.HANDLE_PROJ - P.HANDLE_BAND)
    z0, z1 = P.HANDLE_ZC - P.HANDLE_H / 2, P.HANDLE_ZC + P.HANDLE_H / 2

    def under(half, peak):
        """The area between the door face and an arc. Short arc pieces give the export an even mesh."""
        a, b = V(-half, 0, z0), V(half, 0, z0)
        pts = Part.Arc(a, V(0, peak, z0), b).toShape().discretize(Number=2 * HANDLE_PIECES + 1)
        arcs = [Part.Arc(*pts[i:i + 3]).toShape() for i in range(0, 2 * HANDLE_PIECES, 2)]
        return Part.Face(Part.Wire(arcs + [Part.makeLine(b, a)])).extrude(V(0, 0, z1 - z0))

    bow = L._solid(under(w2, top)).cut(L._solid(under(inner_w2, low)))
    # Round the long edges of the front face, then trim the ends.
    radius = (w2 ** 2 + top ** 2) / (2 * -top)              # of the outer arc

    def front(c):
        return abs(math.hypot(c.x, c.y - (top + radius)) - radius) < 0.2 and c.y < -0.2

    bow = fillet(bow, 2.5, lambda b: b.ZLength < 1e-2 and b.YMax - b.YMin < 20
                 and front(b.Center))
    return bow.common(L.slot("y", (0, P.HANDLE_ZC), P.HANDLE_W, P.HANDLE_H, (top - 1, 1)))


def turn_door(shape, degrees):
    """Return a door part's shape with the door open by this angle."""
    out = shape.copy()
    out.rotate(V(0, *DOOR_AXIS), V(1, 0, 0), degrees)
    return out


def open_door(parts, degrees=DOOR_OPEN_DEG):
    """Return the parts with every door part turned open."""
    return [dict(p, shape=turn_door(p["shape"], degrees)) if "pose" in p else p for p in parts]


def build():
    return body() + chamber() + door()
