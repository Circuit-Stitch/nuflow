"""The NUFLOW front panel: sheet metal, display, controls and printed artwork.

Build:  NUFLOW_MODULES=front_panel freecadcmd build_all.py
Test:   freecadcmd test_front_panel.py

build() returns the parts. write_artwork() writes artwork/front_panel.svg at
true size, from the same shapes as the model.

Sizes that only shape one part are in this file. All others are in params.py.
"""
import math
import os

import FreeCAD as App
import Part

import lib as L
import params as P

V = App.Vector
SVG_PATH = os.path.join(P.OUT, "artwork", "front_panel.svg")
SKIN_X = P.BODY_W / 2 - P.SKIN_T            # inner face of the oven side

GROUND_STUD_HOLE_D = P.GROUND_STUD_HOLE_D

# ---- panel brackets
# The bend spans only the middle of the bracket. This keeps it away from the
# nuts behind the corner screws. The leg widens again behind the bend.
MOUNT_NECK = P.PANEL_H - 2 * P.PANEL_SCREW_IN[1] - 2 * 11.1      # bend length
MOUNT_WING_H = 44.0                         # leg height behind the bend
MOUNT_WING_V = 5.0                          # start of the wide part, from the panel's rear face

OVERLAP_OK = ()


# ================================================================ sheet metal
def front_panel():
    s = L.Sheet("crs_16ga_cream", P.PANEL_X0, P.PANEL_X1, P.PANEL_Z0, P.PANEL_Z1)
    s.relief_w = P.PANEL_RELIEF_W
    span = (P.PANEL_X0 + P.PANEL_FLANGE_END, P.PANEL_X1 - P.PANEL_FLANGE_END)
    for edge in "NS":
        s.flange(edge, P.PANEL_FLANGE, span=span, up=False)
    s.rect(P.VFD_X, P.VFD_Z, *P.WINDOW_CUT)
    s.hole(P.ENC_X, P.ENC_Z, P.ENC_HOLE_D)
    for x in (P.START_X, P.STOP_X):
        s.hole(x, P.BTN_Z, P.BTN_HOLE_D)
    s.hole(P.ESTOP_X, P.ESTOP_Z, P.ESTOP_HOLE_D)
    for x, z in P.VFD_PANEL_STUDS:
        s.hole(x, z, P.VFD_STUD_HOLE_D)
    s.hole(*P.GROUND_STUD, GROUND_STUD_HOLE_D)
    for x, z in P.PANEL_SCREWS:
        s.hole(x, z, P.M3_CLEAR)
    d = P.PANEL_CSK[0]
    part = L.sheet_part("front_panel", "panel", s, (0, P.PANEL_Y1, 0), (1, 0, 0), (0, 0, 1),
                        note="Fit the flush studs. Weld the four corner bars, fill the relief slits, and grind each corner to the outside radius of the bends. Then powder coat. "
                             "Mask the ground stud's thread and the bare ring around it. "
                             f"Countersink the four corner holes on the front face: 90 degrees, {d:.2f} diameter after coating, for M3 ISO 10642 screws")
    before = part["shape"].Volume
    part["shape"] = L.cut_all(part["shape"], [csk_cone(c, d, 0, P.PANEL_Y1 + 1.0) for c in P.PANEL_SCREWS] + corner_waste()).Solids[0]
    flat = part["flat"]
    holes = [w.BoundBox for w in flat["face"].Wires if abs(w.BoundBox.XLength - P.M3_CLEAR) < 1e-3 and abs(w.BoundBox.YLength - P.M3_CLEAR) < 1e-3]
    flat["countersinks"] = [(b.Center.x, b.Center.y, d) for b in holes]
    flat["machined_volume"] = before - part["shape"].Volume      # countersinks and ground corners. The flat pattern does not have them
    return part


def csk_cone(center, d, y0, y1):
    """A 90 degree cone that is d wide at y0 and gets narrower toward y1."""
    depth = min(y1 - y0, d / 2 - 0.05)
    return L.cone("y", center, d, d - 2 * depth, (y0, y0 + depth))


def corner_spans():
    """The X range of each panel end that has no bend."""
    e = P.PANEL_FLANGE_END
    return (P.PANEL_X0, P.PANEL_X0 + e), (P.PANEL_X1 - e, P.PANEL_X1)


def corner_waste():
    """What is ground off the front edge of each flat corner, so that it has the outside radius of the bends."""
    r, out = P.PANEL_EDGE_R, []
    for x0, x1 in corner_spans():
        for z, s in ((P.PANEL_Z0, 1), (P.PANEL_Z1, -1)):
            out.append(L.box(x0, x1, -1, r, z - s, z + s * r).cut(L.cyl("x", (r, z + s * r), 2 * r, (x0 - 1, x1 + 1))))
    return out


def relief_fill():
    """The welded corners: a bar behind each flat corner that continues the flange, and the weld in the slit beside it."""
    deep, w, out = P.SETBACK + 0.5, P.PANEL_RELIEF_W, []
    for x0, x1 in corner_spans():
        slit = (x1 - w, x1) if x1 < 0 else (x0, x0 + w)
        for z, s in ((P.PANEL_Z0, 1), (P.PANEL_Z1, -1)):
            bar = L.box(x0, x1, P.PANEL_Y1, P.PANEL_FLANGE, z, z + s * P.T)
            out.append(L.cut_all(L.fuse_all([bar, L.box(*slit, 0, P.PANEL_Y1, z, z + s * deep)]), corner_waste()))
    return Part.makeCompound([q for c in out for q in c.Solids])


def _mount(name, side):
    """One panel bracket. side is +1 for the right end and -1 for the left."""
    x_out, x_in = side * SKIN_X, side * (P.PANEL_X1 - P.PANEL_MOUNT_TAB)
    zc = P.PANEL_ZC
    s = L.Sheet("crs_16ga", min(x_in, x_out), max(x_in, x_out), P.PANEL_Z0 + P.PANEL_MOUNT_INSET, P.PANEL_Z1 - P.PANEL_MOUNT_INSET, name)
    s.flange("E" if side > 0 else "W", P.PANEL_MOUNT_LEG, span=(zc - MOUNT_NECK / 2, zc + MOUNT_NECK / 2), up=False)
    for x, z in P.PANEL_SCREWS:
        if x * side > 0:
            s.hole(x, z, P.M3_PEM)
    shape, flat = s.build((0, P.PANEL_Y1 + P.T, 0), (1, 0, 0), (0, 0, 1))

    # Widen the leg and drill it, in the folded part and in the flat pattern.
    v0, v1, half = MOUNT_WING_V, P.PANEL_MOUNT_LEG, MOUNT_WING_H / 2
    leg_x = (x_out, x_out - side * P.T)
    nut_y = P.PANEL_MOUNT_SCREW_Y
    shape = L.fuse_all([shape, L.box(*leg_x, P.PANEL_Y1 + v0, P.PANEL_Y1 + v1, zc - half, zc + half)])
    shape = L.cut_all(shape, [L.cyl("x", (nut_y, z), P.M3_PEM, (leg_x[0] - 5, leg_x[0] + 5))
                              for z in P.PANEL_MOUNT_SCREW_Z]).Solids[0]
    bend = flat["bends"][0]
    base = bend["p0"][0] + side * (s.allowance / 2 - s.setback)     # flat x where v is 0
    mid = (bend["p0"][1] + bend["p1"][1]) / 2                       # flat y at zc

    def fx(v):
        return base + side * v

    wing = Part.makePlane(v1 - v0, 2 * half, V(min(fx(v0), fx(v1)), mid - half, 0))
    face = L.fuse_all([flat["face"], wing])
    face = L.cut_all(face, [Part.Face(Part.Wire(Part.makeCircle(
        P.M3_PEM / 2, V(fx(nut_y - P.PANEL_Y1), mid + z - zc, 0)))) for z in P.PANEL_MOUNT_SCREW_Z])
    flat["face"] = face.Faces[0]
    bb = flat["face"].BoundBox
    if len(face.Faces) != 1 or abs(bb.XMin) > 1e-6 or abs(bb.YMin) > 1e-6:
        raise ValueError(f"{name}: the flat pattern moved")
    flat["size"] = (bb.XLength, bb.YLength)
    return L.part(name, "panel", shape, "crs_16ga", "sheet_metal", flat,
                  note="M3 self-clinching nuts at four holes. The two at the panel are 5.0 from the edge. "
                       f"Countersink their mouths on the panel side: 90 degrees, {P.PANEL_NUT_CSK_D} diameter")


def mount_nuts():
    """The clinch nuts of both brackets. The panel screws' cones enter the front nuts, so those have a countersink."""
    d, h = P.M3_NUT_HEAD
    y0, y1 = P.PANEL_Y1, P.PANEL_Y1 + P.T
    out = []
    for c in P.PANEL_SCREWS:
        nut = L.fuse_all([L.cyl("y", c, P.M3_PEM, (y0, y1)), L.cyl("y", c, d, (y1, y1 + h))])
        out.append(L.cut_all(nut, [L.cyl("y", c, 3.0, (y0 - 1, y1 + h + 1)), csk_cone(c, P.PANEL_NUT_CSK_D, y0, y1)]))
    for s in (-1, 1):
        for z in P.PANEL_MOUNT_SCREW_Z:
            c, x0, x1 = (P.PANEL_MOUNT_SCREW_Y, z), s * SKIN_X, s * (SKIN_X - P.T)
            nut = L.fuse_all([L.cyl("x", c, P.M3_PEM, (x0, x1)), L.cyl("x", c, d, (x1, x1 - s * h))])
            out.append(nut.cut(L.cyl("x", c, 3.0, (x0 + s, x1 - s * (h + 1)))))
    return Part.makeCompound(out)



# ================================================================ hardware
def panel_screws():
    """M3 ISO 10642 screws. Each head is level with the panel face and has a 2 mm hex socket."""
    sharp, depth, real = P.PANEL_CSK
    flats, deep = P.PANEL_HEX
    r, out = flats / math.sqrt(3), []
    for x, z in P.PANEL_SCREWS:
        head = L.cone("y", (x, z), sharp, 3.0, (0, depth)).common(L.cyl("y", (x, z), real, (0, depth)))
        hexagon = L.prism("y", [(x + r * math.cos(math.pi / 3 * i), z + r * math.sin(math.pi / 3 * i)) for i in range(6)], (-1, deep))
        out.append(L.fuse_all([head, L.cyl("y", (x, z), 3.0, (depth - 0.2, P.PANEL_SCREW_L))]).cut(hexagon))
    return Part.makeCompound(out)


def ground_stud():
    """The ground stud behind the panel, with its nut. Its flush head is in panel_stud_heads."""
    y = P.PANEL_Y1
    return L.fuse_all([L.cyl("y", P.GROUND_STUD, 4.0, (y, 12)), L.cyl("y", P.GROUND_STUD, P.GROUND_STUD_NUT, (y, y + 3.2))])


# ================================================================ display
def vfd_glass():
    x, z, y = P.VFD_X, P.VFD_Z, P.VFD_TUBE_Y
    w, h = P.VFD_GLASS
    depth = P.VFD_TUBE_T
    tube = L.rrect("y", (x, z), w, h, 1.0, (y, y + depth))
    return L.fuse_all([tube, vfd_nub()])


def vfd_nub():
    """The vacuum seal under the glass. The real one is uneven. This shape is its measured size, narrower at the end."""
    d, length = P.VFD_NUB
    z0, c = P.VFD_Z - P.VFD_GLASS[1] / 2, (P.VFD_X, P.VFD_TUBE_Y + P.VFD_NUB_Y)
    taper = length * 0.4
    return L.fuse_all([L.cyl("z", c, d, (z0 - length + taper, z0)), L.cone("z", c, d / 2, d, (z0 - length, z0 - length + taper))])


def vfd_board():
    w, h, t = P.VFD_BOARD
    y = P.VFD_BOARD_Y
    board = L.rrect("y", (P.VFD_X, P.VFD_Z), w, h, 0.5, (y, y + t))
    return L.cut_all(board, [L.cyl("y", c, P.VFD_HOLE_D, (y - 1, y + t + 1)) for c in P.VFD_HOLES])


def vfd_rear_parts():
    """T2, C19 and blocks for the other parts. Only the heights of T2 and C19 are measured.

    Positions come from the rear photos. The other blocks are within about 3 mm.
    """
    y = P.VFD_BOARD_Y + P.VFD_BOARD[2]
    right, top = P.VFD_X + P.VFD_BOARD[0] / 2, P.VFD_Z + P.VFD_BOARD[1] / 2

    def at(u, v):                           # from the left and top edges, seen from the rear
        return right - u, top - v

    out = [L.cyl("y", at(u, v), d, (y, y + h)) for u, v, d, h in (
        (*P.VFD_C19_AT, P.VFD_C19_H), (102, 31, 8.0, 12.0), (82, 16.5, 10.0, 5.0), (76, 32, 6.3, 7.0))]
    out += [L.rrect("y", at(u, v), w, h, 0.3, (y, y + d)) for u, v, w, h, d in (
        (152, 21, 14.0, 14.0, 2.5), (54, 22, 6.0, 5.0, 1.7), (102, 14, 6.0, 5.0, 1.7),
        (65, 23, 6.5, 9.0, 2.3), (93.5, 26.5, 6.5, 9.0, 2.3), (132, 33, 6.5, 9.5, 2.3), (194, 19, 5.0, 4.0, 2.0))]
    ww, wh, cw, ch = P.VFD_T2_SIZE          # T2: the winding and the taped core that crosses it
    t2 = at(*P.VFD_T2_AT)
    out.append(L.fuse_all([L.rrect("y", t2, ww, wh, 3.0, (y, y + P.VFD_T2_H)), L.rrect("y", t2, cw, ch, 0.3, (y, y + P.VFD_T2_H))]))
    # The CN1 pin strip. The adapter's socket sits on it.
    out.append(L.box(P.ADAPTER_X - 11.43, P.ADAPTER_X + 11.43, y, y + 2.3, P.ADAPTER_PIN_Z - 2.54, P.ADAPTER_PIN_Z + 2.54))
    return Part.makeCompound(out)


def vfd_slide_plate():
    """The plate that carries the display's right stud. It slides along X before its nut is tightened."""
    (x, z), (w, h, e) = P.VFD_HOLES[1], P.VFD_SLIDE
    s = L.flat_plate("crs_16ga", x - w / 2, x + w / 2, z + e - h, z + e)
    s.hole(x, z, P.VFD_STUD_HOLE_D)
    s.slot(*P.VFD_SLIDE_STUD, *P.VFD_SLOT)
    return L.sheet_part("vfd_slide_plate", "display", s, (0, P.PANEL_Y1 + P.T, 0), (1, 0, 0), (0, 0, 1),
                        note="Press an M3 flush stud into the round hole. Mask the slot area from powder coat")


def vfd_standoffs():
    """The studs that hold the display board, their spacers and nuts, and the slide plate's nut."""
    y1 = P.VFD_BOARD_Y
    y2 = y1 + P.VFD_BOARD[2]
    back = P.PANEL_Y1 + P.T                 # rear face of the slide plate
    out = [L.fuse_all([L.cyl("y", c, 6.0, (y0, y1)), L.cyl("y", c, 3.0, (y0, y2 + 5.0)), L.cyl("y", c, 6.0, (y2, y2 + 2.9))])
           for c, y0 in zip(P.VFD_HOLES, (P.PANEL_Y1, back))]
    out[1] = L.fuse_all([out[1], L.cyl("y", P.VFD_HOLES[1], P.VFD_STUD_HOLE_D, (P.PANEL_Y1, back))])
    c = P.VFD_SLIDE_STUD
    out.append(L.fuse_all([L.cyl("y", c, 3.0, (P.PANEL_Y1, P.PANEL_Y1 + 6.5)), L.cyl("y", c, 7.0, (back, back + 0.5)),
                           L.cyl("y", c, 6.0, (back + 0.5, back + 2.9))]))
    return Part.makeCompound(out)


def vfd_pad():
    """Two strips that miss the CN1 pins and the tube's seal tip."""
    z0 = P.VFD_Z - P.VFD_BOARD[1] / 2
    return Part.makeCompound([L.box(P.VFD_X + a, P.VFD_X + b, P.PANEL_Y1, P.VFD_BOARD_Y, z0 + 1.0, z0 + 6.0)
                              for a, b in ((-95, -62), (20, 80))])


def _step(name):
    shape = Part.Shape()
    shape.read(os.path.join(P.HERE, "vendor", name))
    return shape


def _place(shape, matrix):
    out = shape.copy()
    out.transformShape(matrix, True)
    return out


def _rows(m):
    return [list(m.A[i:i + 4]) for i in range(0, 16, 4)]


def vfd_adapter():
    """The adapter board from its STEP file.

    Pin 1 of J1 meets pin 1 of CN1 only when the board reaches up from the
    header. Seen from the rear, CN1 pin 1 is at the left end of the upper row.
    """
    # Header center in the STEP file, from the board layout: pin 1 at (131.5, -104.5), 2.54 pitch.
    hx, hy = 131.5 + 1.27, -104.5 + 4 * 2.54
    m = App.Matrix(0, -1, 0, P.ADAPTER_X + hy,
                   0, 0, 1, P.ADAPTER_Y,
                   -1, 0, 0, P.ADAPTER_PIN_Z + hx,
                   0, 0, 0, 1)
    file = "vfd_adapter_v4.step"
    return L.part("vfd_adapter", "display", _place(_step(file), m), "pcb_green", "bought",
                  asset="vendor/" + file, matrix=_rows(m), note="The CN1 header holds it")


# ================================================================ controls
def encoder():
    """The encoder board and its small parts, from the STEP file.

    The STEP file's encoder has a 20 mm shaft, which would pass through the
    knob. encoder_shaft replaces it. The cable sockets face left and right.
    """
    m = App.Matrix(0, -1, 0, P.ENC_X,
                   0, 0, -1, P.ENC_BOARD_Y + P.ENC_BOARD[2],
                   1, 0, 0, P.ENC_Z,
                   0, 0, 0, 1)
    solids = [s for s in _step("adafruit_4991_encoder.step").Solids if s.BoundBox.ZMax < P.ENC_BOARD[2] + 5]
    return _place(Part.makeCompound(solids), m)


def encoder_shaft():
    c, y = (P.ENC_X, P.ENC_Z), P.ENC_BODY_Y
    w, h, d = P.ENC_BODY
    body = L.box(c[0] - w / 2, c[0] + w / 2, y, y + d, c[1] - h / 2, c[1] + h / 2)
    body.rotate(V(c[0], 0, c[1]), V(0, 1, 0), 45)
    bd, bl = P.ENC_BUSHING
    nut = Part.Face(Part.makePolygon([V(c[0] + 5.77 * math.cos(a), -2.0, c[1] + 5.77 * math.sin(a))
                                      for a in (math.pi / 3 * i for i in range(7))])).extrude(V(0, 2.0, 0))
    sd, sl = P.ENC_SHAFT
    return L.fuse_all([body, L.cyl("y", c, bd, (y - bl, y)), nut, L.cyl("y", c, sd, (y - sl, y))])


def knob():
    """Return the grip and the metal cap."""
    c, d, y0, y1 = (P.ENC_X, P.ENC_Z), P.KNOB[0], P.KNOB_Y0, P.KNOB_Y0 + P.KNOB[1]
    cap_d, cap_t = d - 6.5, 2.0
    grip = L.cyl("y", c, d, (y0 + 0.6, y1))
    rim = [e for e in grip.Edges if e.isClosed() and abs(e.BoundBox.YMax - (y0 + 0.6)) < 1e-6]
    grip = grip.makeChamfer(1.0, rim)
    ribs = [L.cyl("y", (c[0] + (d / 2 + 0.35) * math.cos(a), c[1] + (d / 2 + 0.35) * math.sin(a)), 1.6, (y0 - 1, y1 + 1))
            for a in (2 * math.pi * i / 40 for i in range(40))]
    shaft_y = P.ENC_BODY_Y - P.ENC_SHAFT[1]
    grip = L.cut_all(grip, ribs + [L.cyl("y", c, cap_d, (y0 - 1, y0 + cap_t)),
                                   L.cyl("y", c, P.ENC_SHAFT[0], (shaft_y - 0.3, y1 + 1)),
                                   L.cyl("y", c, 15.0, (y1 - 4.0, y1 + 1))])
    cap = L.cyl("y", c, cap_d, (y0, y0 + cap_t))
    rim = [e for e in cap.Edges if e.isClosed() and abs(e.BoundBox.YMax - y0) < 1e-6]
    cap = cap.makeChamfer(0.5, rim)
    cap = L.cut_all(cap, [L.slot("y", (c[0], c[1] + cap_d / 2 - 3.8), 0.9, 5.0, (y0 - 1, y0 + 0.4))])
    return grip, cap


def button(x):
    """Return the black frame with its body, and the colored cap."""
    c = (x, P.BTN_Z)
    w, h, out = P.BTN_HEAD
    cw, ch = P.BTN_CAP
    frame_y = -out + 1.5                    # the cap stands proud of the frame
    frame = L.rrect("y", c, w, h, 1.8, (frame_y, 0))
    rim = [e for e in frame.Edges if e.BoundBox.YMax < frame_y + 1e-6]
    frame = frame.makeChamfer(0.7, rim)
    floor = -2.0
    frame = L.cut_all(frame, [L.rrect("y", c, cw + 0.5, ch + 0.5, 1.0, (frame_y - 1, floor))])
    nut_d, depth = P.BTN_BODY
    back = [L.cyl("y", c, 15.9, (0, 20.0)), L.cyl("y", c, nut_d, (P.PANEL_Y1, P.PANEL_Y1 + 3.5)),
            L.rrect("y", c, 13.0, 13.0, 1.0, (20.0, depth - 5.0))]
    back += [L.box(x + dx - 1.4, x + dx + 1.4, depth - 5.0, depth, P.BTN_Z - 0.4, P.BTN_Z + 0.4) for dx in (-4, 4)]
    cap = L.rrect("y", c, cw, ch, 0.8, (-out, floor))
    rim = [e for e in cap.Edges if e.BoundBox.YMax < -out + 1e-6]
    return L.fuse_all([frame] + back), cap.makeFillet(0.6, rim)


# ================================================================ emergency stop
NECK_Y = -18.0                              # rear of the mushroom head


def estop_ring():
    c = (P.ESTOP_X, P.ESTOP_Z)
    d, t = P.ESTOP_RING
    return L.cyl("y", c, d, (-t, 0)).cut(L.cyl("y", c, P.ESTOP_HOLE_D, (-t - 1, 1)))


def estop_head():
    """A mushroom head with the three turn-to-release marks."""
    x, z = P.ESTOP_X, P.ESTOP_Z
    r, front = P.ESTOP_HEAD[0] / 2, -P.ESTOP_HEAD[1]
    pts = [(0, NECK_Y), (r - 4.5, NECK_Y), (r, NECK_Y - 6.0), (r - 0.4, front + 6.0)]
    edges = [Part.makeLine(V(x + a[0], a[1], z), V(x + b[0], b[1], z)) for a, b in zip(pts, pts[1:])]
    edges.append(Part.Arc(V(x + r - 0.4, front + 6.0, z), V(x + r - 2.6, front + 2.5, z), V(x + r - 6.5, front + 1.0, z)).toShape())
    edges.append(Part.Arc(V(x + r - 6.5, front + 1.0, z), V(x + (r - 6.5) / 2, front + 0.25, z), V(x, front, z)).toShape())
    edges.append(Part.makeLine(V(x, front, z), V(x, NECK_Y, z)))
    head = Part.Face(Part.Wire(edges)).revolve(V(x, 0, z), V(0, 1, 0), 360)
    head = L._solid(head.Solids[0] if head.Solids else Part.Solid(head))
    marks, outer = [], r - 7.0
    for i in range(3):
        band = Part.makeCylinder(outer, 6, V(x, front - 1, z), V(0, 1, 0), 75).cut(
            Part.makeCylinder(outer - 0.8, 6, V(x, front - 1, z), V(0, 1, 0), 360))
        band.rotate(V(x, 0, z), V(0, 1, 0), 120 * i + 20)
        marks.append(band)
    grooves = Part.makeCompound(marks).cut(L.moved(head, y=0.5))
    return head.cut(grooves)


def estop_neck():
    c = (P.ESTOP_X, P.ESTOP_Z)
    y = -P.ESTOP_RING[1]
    return L.fuse_all([L.cyl("y", c, 29.0, (y - 6.0, y)), L.cyl("y", c, 25.0, (NECK_Y, y - 6.0))])


def estop_liner():
    """An insulating box around the contact blocks, and a hood over their terminals and wires. It is open at the rear."""
    t, g, (y0, y1) = P.ESTOP_LINER_T, P.ESTOP_LINER_GAP, P.ESTOP_LINER_Y
    w, h, depth = P.ESTOP_BODY
    x, z, hw, hh = P.ESTOP_X, P.ESTOP_Z, w / 2 + g, h / 2 + g
    step = depth + 0.15                     # inner face of the wall between the box and the hood
    # The hood is smaller, because the heat shield's edge and side flange are beside it.
    x1, z1 = P.HEAT_SHIELD_X[1] - P.SHIELD_T - 0.6, P.WALL_TOP_Z - 1.1
    outer = L.fuse_all([L.box(x - hw - t, x + hw + t, y0, step + t, z - hh - t, z + hh + t), L.box(x - hw - t, x1, step, y1, z - hh - t, z1)])
    inner = L.fuse_all([L.box(x - hw, x + hw, y0 - 1, step, z - hh, z + hh), L.box(x - hw, x1 - t, step - 1, y1 + 1, z - hh, z1 - t)])
    return outer.cut(inner)


def estop_body():
    """The bushing, the fixing collar and two contact blocks with screw terminals."""
    x, z = P.ESTOP_X, P.ESTOP_Z
    w, h, depth = P.ESTOP_BODY
    y0, y1 = P.PANEL_Y1, P.PANEL_Y1 + 12.0
    out = [L.cyl("y", (x, z), 22.0, (-P.ESTOP_RING[1], y1)), L.rrect("y", (x, z), w, h - 6.5, 3.0, (y0, y1))]
    for sx in (-1, 1):
        cx = x + sx * w / 4
        block = L.rrect("y", (cx, z), w / 2 - 0.8, h, 1.0, (y1, depth))
        out.append(L.cut_all(block, [L.cyl("y", (cx, z + dz), 6.0, (depth - 3.0, depth + 1)) for dz in (-16, 16)]))
    return L.fuse_all(out)


# ================================================================ artwork
def _title(entry):
    """NUFLOW in the wide, heavy letters of the concept image. Drawn here, not from a font."""
    h, stem, bar = 6.5, 2.2, 1.55           # drawing units. The result is scaled to the entry

    def ink(*points):
        return L.prism("y", points, (-P.INK_T, 0))

    def rect(x0, x1, z0, z1):
        return ink((x0, z0), (x1, z0), (x1, z1), (x0, z1))

    def rounded(x0, x1, z0, z1, r):
        return L.rrect("y", ((x0 + x1) / 2, (z0 + z1) / 2), x1 - x0, z1 - z0, r, (-P.INK_T, 0))

    n = [rect(0, stem, 0, h), rect(7.3 - stem, 7.3, 0, h), ink((0, h), (2.9, h), (7.3, 0), (4.4, 0))]
    u = [rounded(0, 7.3, 0, h, 2.1), rect(0, 7.3, 3, h)]
    u_hole = [rounded(stem, 7.3 - stem, bar, h, 0.8), rect(stem, 7.3 - stem, 3, h + 1)]
    f = [rect(0, stem, 0, h), rect(0, 6.4, h - bar, h), rect(0, 5.9, 2.25, 2.25 + bar)]
    ell = [rect(0, stem, 0, h), rect(0, 6.0, 0, bar)]
    o = [rounded(0, 7.7, 0, h, 2.1)]
    o_hole = [rounded(stem, 7.7 - stem, bar, h - bar, 0.8)]
    s = 2.2
    w = [ink((a, h), (a + s, h), (b + s, 0), (b, 0)) for a, b in ((0, 1.7), (3.65, 1.7), (3.65, 5.6), (7.3, 5.6))]
    x, letters = 0.0, []
    for solids, holes, width in ((n, [], 7.3), (u, u_hole, 7.3), (f, [], 6.4), (ell, [], 6.0), (o, o_hole, 7.7), (w, [], 9.5)):
        letters.append(L.moved(L.cut_all(L.fuse_all(solids), holes), x=x))
        x += width + 0.76
    shape = Part.makeCompound([sol for c in letters for sol in c.Solids])
    m = App.Matrix()
    m.A11, m.A33 = entry["width"] / (x - 0.76), entry["cap"] / h
    m.A14, m.A34 = entry["x"], entry["z"]
    return shape.transformGeometry(m)


def _ring_text():
    """EMERGENCY over the top and STOP under the bottom of the yellow ring."""
    r, cap = P.RING_TEXT["radius"], P.RING_TEXT["cap"]
    out = []
    for string, sign, gap in ((P.RING_TEXT["top"], 1, 1.0), (P.RING_TEXT["bottom"], -1, 1.0)):
        letters = L.letters(string, cap, -P.ESTOP_RING[1])
        x = -(sum(w for _, w in letters) + gap * (len(letters) - 1)) / 2
        base = r - cap / 2 if sign > 0 else -(r + cap / 2)
        for shape, w in letters:
            turn = math.degrees((x + w / 2) / r) * sign
            shape = L.moved(shape, x=P.ESTOP_X, z=P.ESTOP_Z + base)
            shape.rotate(V(P.ESTOP_X, 0, P.ESTOP_Z), V(0, 1, 0), turn)
            out += shape.Solids
            x += w + gap
    return Part.makeCompound(out)


def print_parts():
    def ink(x0, x1, z0, z1):
        return L.box(x0, x1, -P.INK_T, 0, z0, z1)

    out = [("print_logo", L.artwork(P.LOGO_JSON, P.LOGO_H, P.LOGO_X, P.LOGO_Z, 0), "ink_black")]
    for entry in P.PRINT_TEXT:
        out.append((entry["name"], (_title if entry["name"] == "print_title" else L.spaced_text)(entry), entry["ink"]))
    out.append(("print_lines", Part.makeCompound([ink(x - w / 2, x + w / 2, z0, z1) for x, z0, z1, w in P.PRINT_LINES]),
                "ink_black"))
    for name, z0, z1 in P.STRIPES:
        out.append((name.replace("ink", "print_stripe"), ink(*P.STRIPE_X, z0, z1), name))
    out.append(("print_estop", _ring_text(), P.RING_TEXT["ink"]))
    return [L.part(name, "artwork", shape, material, "print") for name, shape, material in out]


def write_artwork(parts, path=SVG_PATH):
    """Write the print file. One SVG unit is 1 mm. Guides are hidden and must not be printed."""
    w, h = P.PANEL_W, P.PANEL_H
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">',
            "<title>NUFLOW front panel artwork</title>",
            "<desc>True size. Print the panel group on the panel face. Print the ring group on the yellow emergency stop "
            "ring. The guides group is hidden. It shows the panel outline and holes.</desc>"]
    prints = [p for p in parts if p["kind"] == "print"]
    for group, chosen in (("panel", [p for p in prints if p["name"] != "print_estop"]),
                          ("ring", [p for p in prints if p["name"] == "print_estop"])):
        rows.append(f'<g id="{group}" fill-rule="evenodd">')
        rows += [f'<path id="{p["name"]}" fill="{P.COLORS[p["material"]]}" d="{L.svg_path(p["shape"], P.PANEL_X0, P.PANEL_Z1)}"/>' for p in chosen]
        rows.append("</g>")

    def circle(x, z, d, more=""):
        return f'<circle cx="{x - P.PANEL_X0:.3f}" cy="{P.PANEL_Z1 - z:.3f}" r="{d / 2:.3f}"{more}/>'

    ww, wh, wr = P.WINDOW_CUT
    rows.append('<g id="guides" display="none" fill="none" stroke="#00A0FF" stroke-width="0.1">')
    rows.append(f'<rect id="panel_outline" width="{w:.3f}" height="{h:.3f}"/>')
    rows.append(f'<rect id="window" x="{P.WINDOW_X0 - P.PANEL_X0:.3f}" y="{P.PANEL_Z1 - P.WINDOW_Z1:.3f}" '
                f'width="{ww:.3f}" height="{wh:.3f}" rx="{wr}"/>')
    rows += [circle(x, z, d) for x, z in P.PANEL_SCREWS for d in (P.M3_CLEAR, P.PANEL_CSK[0])]
    rows += [circle(P.ENC_X, P.ENC_Z, P.ENC_HOLE_D), circle(P.START_X, P.BTN_Z, P.BTN_HOLE_D),
             circle(P.STOP_X, P.BTN_Z, P.BTN_HOLE_D), circle(P.ESTOP_X, P.ESTOP_Z, P.ESTOP_HOLE_D),
             circle(P.ESTOP_X, P.ESTOP_Z, P.ESTOP_RING[0])]
    rows += ["</g>", "</svg>"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


# ================================================================ builder interface
def build():
    def add(name, group, shape, material, **extra):
        parts.append(L.part(name, group, shape, material, "bought", **extra))

    parts = [front_panel(), _mount("panel_mount_left", -1), _mount("panel_mount_right", 1)]
    add("panel_screws", "panel", panel_screws(), "stainless_rod", note="M3 x 8 ISO 10642, 2 mm hex key. Level with the panel face")
    add("panel_mount_nuts", "panel", mount_nuts(), "zinc_steel", note="M3 clinch nuts. The four at the panel have a small countersink")
    add("panel_ground_stud", "panel", ground_stud(), "zinc_steel", note="Between the divider and the emergency stop, with room for a socket")
    add("panel_relief_fill", "panel", relief_fill(), "crs_16ga_cream", note="Four 16 ga bars, 24 x 13.5, welded behind the corners, and the weld in the slits. Ground to the radius of the bends before the powder coat")

    lw, lh, lt = P.LENS
    add("vfd_lens", "display", L.rrect("y", (P.VFD_X, P.VFD_Z), lw, lh, 1.5, (P.PANEL_Y1, P.PANEL_Y1 + lt)), "lens_smoke",
        note="Held by clear tape around the window")
    add("vfd_glass", "display", vfd_glass(), "glass_vfd")
    add("vfd_board", "display", vfd_board(), "pcb_green")
    add("vfd_rear_parts", "display", vfd_rear_parts(), "plastic_black")
    parts.append(vfd_slide_plate())
    add("vfd_standoffs", "display", vfd_standoffs(), "zinc_steel")
    heads = [(c, P.VFD_STUD_HOLE_D) for c in P.VFD_PANEL_STUDS] + [(P.GROUND_STUD, GROUND_STUD_HOLE_D)]
    add("panel_stud_heads", "panel", Part.makeCompound([L.cyl("y", c, d, (0, P.PANEL_Y1)) for c, d in heads]),
        "crs_16ga_cream", note="Flush stud heads. Fill and sand over them before the powder coat")
    add("vfd_pad", "display", vfd_pad(), "rubber_black")
    parts.append(vfd_adapter())

    add("encoder", "controls", encoder(), "pcb_green")
    add("encoder_shaft", "controls", encoder_shaft(), "zinc_steel")
    grip, cap = knob()
    add("knob_grip", "controls", grip, "plastic_black")
    add("knob_cap", "controls", cap, "aluminum")
    for name, x, color in (("start", P.START_X, "plastic_green"), ("stop", P.STOP_X, "plastic_red")):
        frame, cap = button(x)
        add(f"{name}_bezel", "controls", frame, "plastic_black")
        add(f"{name}_cap", "controls", cap, color)

    add("estop_ring", "estop", estop_ring(), "plastic_yellow")
    add("estop_head", "estop", estop_head(), "plastic_red")
    add("estop_neck", "estop", estop_neck(), "plastic_black")
    add("estop_body", "estop", estop_body(), "plastic_black", note="The normally closed contacts carry 120 VAC")
    add("estop_liner", "estop", estop_liner(), "plastic_white", note="Folded from 0.43 polypropylene sheet, UL 94 V-0. It keeps the 120 VAC terminals and wires "
        "off the foot bolt, the tray, the panel flanges and the heat shield. It slides over the contact blocks from the rear")
    parts += print_parts()
    write_artwork(parts)
    return parts
