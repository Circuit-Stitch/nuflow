"""Electronics, chamber parts and door switches for the Nuflow enclosure.

build() returns every part in its world position. Units are mm.

    NUFLOW_MODULES=internals freecadcmd build_all.py
    freecadcmd test_internals.py

Fits and small sizes that only this module uses are in the LOCAL section.
"""
import math
import os

import FreeCAD as App
import Part

import lib as L
import params as P

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
DOWN_Y = (0, -1, 0)

# ================================================================ LOCAL
BOARD_PAD = 6.0                     # pads under the boards that have no mounting holes
WATCHDOG = dict(size=(50.0, 70.0, 1.6), standoff=10.0, hole_in=3.5)      # perfboard
ISO_L = 45.72                       # USB isolator board, without its socket

M3_HEAD, M4_HEAD, M5_HEAD = (5.7, 1.65), (P.M4_HEAD_D, P.M4_HEAD_H), (9.5, 2.75)
M3_NUT, M4_NUT, M5_NUT = (5.5, 2.4), (7.0, 3.2), (8.0, 4.7)     # across flats, thickness

# Generic parts on the sample board, in rows from its front edge. Sizes are in mm.
# Each row: front and rear edge, part width, gap between parts, height.
# BOARD_LOOKS in render/build_blend.py colors the rows by the same distances.
BOARD_ROWS = [(8.0, 16.0, 18.0, 6.0, 4.0), (26.0, 27.3, 2.0, 4.0, 0.6), (36.0, 50.0, 14.0, 14.0, 1.4),
              (58.0, 59.3, 2.0, 4.0, 0.6), (66.0, 72.0, 5.0, 7.0, 1.6)]
BOARD_MARGIN = 6.0                  # least distance from a part to the side edges

COVER_LINE = 46.35                  # the control board's mains end to the front of its cover. The supply ends at 45.6

OVERLAP_OK = []


# ================================================================ helpers
def sgn(a, b):
    return 1 if b > a else -1


def compound(*shapes):
    return Part.makeCompound([s for g in shapes for s in (g if isinstance(g, (list, tuple)) else [g])])


def hexagon(axis, center, flats, span):
    r = flats / math.sqrt(3)
    pts = [(center[0] + r * math.cos(math.radians(60 * i)), center[1] + r * math.sin(math.radians(60 * i)))
           for i in range(6)]
    return L.prism(axis, pts, span)


def bolt(axis, center, d, head, seat, end, nut=None, nut_at=None):
    """A button head screw with a hex socket. seat is the face under the head and end is the tip.

    nut_at is the face the nut rests on. The nut lies between that face and the tip.
    """
    s = sgn(seat, end)
    top = seat - s * head[1]
    body = L.fuse_all([L.cyl(axis, center, d, (seat - s * 0.01, end)), L.cyl(axis, center, head[0], (top, seat))])
    body = body.cut(hexagon(axis, center, d * 0.62, (top, top + s * head[1] * 0.55)))
    if nut:
        body = L.fuse_all([body, hexagon(axis, center, nut[0], (nut_at, nut_at + s * nut[1]))])
    return body


def rivet(axis, center, face, back):
    """A blind rivet. face is the surface under its head and back is the far surface of the sheet it holds to."""
    s = sgn(face, back)
    d, head_d, head_h = P.WARN_RIVET
    return L.fuse_all([L.cyl(axis, center, head_d, (face - s * head_h, face)), L.cyl(axis, center, d, (face, back)),
                       L.cyl(axis, center, P.WARN_RIVET_BLIND[0], (back, back + s * P.CLIP_RIVET_BLIND))])


def tube(axis, center, od, wall, span):
    return L.cyl(axis, center, od, span).cut(L.cyl(axis, center, od - 2 * wall, (min(span) - 1, max(span) + 1)))


def item_box(name):
    """Limits of a bay item as (x0, x1, y0, y1, z0, z1)."""
    i = P.BAY_ITEMS[name]
    (x, y, z), (w, d, h) = i["pos"], i["size"]
    return x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h


def item(name, shape, material, **extra):
    note = P.BAY_ITEMS[name].get("note")
    if note:
        extra.setdefault("note", note)
    return L.part(name, "electronics", shape, material, "bought", **extra)


def rear_cut(name):
    """X, Z and size of a fitting's opening, and the inner and outer faces of the metal around it."""
    sheet, x, z, size = next((s, x, z, size) for n, s, _, x, z, size in P.REAR_CUTS if n == name)
    y = P.BODY_REAR_Y
    return x, z, size, *((y - P.SKIN_T, y) if sheet == "oven_rear_panel" else (y, y + P.T))


# ================================================================ electronics
def electronics():
    out = []

    # Plate, with holes for its studs and tapped holes for the parts on it.
    x0, x1, y0, y1, z0, z1 = item_box("ssr_plate")
    sx, sy = P.SSR_AT
    taps = [((sx, sy + a * P.SSR_HOLES[0] / 2), 4.0) for a in (-1, 1)]
    tx, ty, _ = P.BAY_ITEMS["thermostat_70c"]["pos"]
    taps += [((tx, ty + a * P.THERMOSTAT_70[3] / 2), 3.0) for a in (-1, 1)]
    fin_taps = [(x, sum(y) / 2) for x in P.SSR_FINS["screws_x"] for y in P.SSR_FINS["y"]]
    taps += [(c, 4.0) for c in fin_taps]
    plate = L.cut_all(L.box(x0, x1, y0, y1, z0, z1), [L.cyl("z", c, P.M4_CLEAR, (z0 - 1, z1 + 1)) for c in P.SSR_PLATE_STUDS]
                      + [L.cyl("z", c, d, (z0 - 1, z1 + 1)) for c, d in taps])
    out.append(item("ssr_plate", plate, "aluminum"))

    # SSR, with its cover up. Its screws sit in open pockets at both ends.
    x0, x1, y0, y1, z0, z1 = item_box("ssr")
    sw, sl = x1 - x0, y1 - y0
    ssr = L.fuse_all([L.rrect("z", (sx, sy), sw, sl, 3, (z0, z1 - 6)), L.rrect("z", (sx, sy), sw - 4, sl * 0.46, 2, (z1 - 7, z1))])
    ssr = L.cut_all(ssr, [L.cyl("z", (sx + a * 12.7, sy + b * 21.5), 7, (z1 - 9, z1 + 1)) for a in (-1, 1) for b in (-1, 1)]
                    + [L.cyl("z", c, 4.9, (z0 - 1, z1)) for c, _ in taps[:2]] + [L.cyl("z", c, 10.0, (z0 + SSR_FLANGE, z1)) for c, _ in taps[:2]])
    out.append(item("ssr", ssr, "plastic_black"))
    screws = [bolt("z", c, 4.0, M4_HEAD, z0 + SSR_FLANGE, z0 - P.SSR_PLATE[2] + 0.5) for c, _ in taps[:2]]

    # Finned blocks beside the SSR. Two screws hold each one.
    q = P.SSR_FINS
    for name in ("ssr_fins_front", "ssr_fins_rear"):
        x0, x1, y0, y1, z0, z1 = item_box(name)
        step = (y1 - y0 - q["t"]) / (q["n"] - 1)
        block = L.fuse_all([L.box(x0, x1, y0, y1, z0, z0 + q["base"])] + [L.box(x0, x1, y0 + i * step, y0 + i * step + q["t"], z0, z1) for i in range(q["n"])])
        at = [(x, (y0 + y1) / 2) for x in q["screws_x"]]
        block = L.cut_all(block, [L.cyl("z", c, P.M4_CLEAR, (z0 - 1, z1)) for c in at] + [L.cyl("z", c, 11.0, (z0 + q["base"], z1 + 1)) for c in at])
        out.append(item(name, block, "aluminum"))

    # Electronics thermostat, flat on the plate.
    x0, x1, y0, y1, z0, z1 = item_box("thermostat_70c")
    c = (tx, ty)
    t = [L.slot("z", c, 9, y1 - y0, (z0, z0 + 1)), L.cyl("z", c, P.THERMOSTAT_70[0], (z0, z1 - 3.5))] + [
        L.box(tx + a * 5 - 0.4, tx + a * 5 + 0.4, ty - 3, ty + 3, z1 - 4, z1) for a in (-1, 1)]
    t = L.cut_all(L.fuse_all(t), [L.cyl("z", q, 3.5, (z0 - 1, z0 + 2)) for q, _ in taps[2:4]])
    out.append(item("thermostat_70c", t, "zinc_steel"))
    screws += [bolt("z", q, 3.0, M3_HEAD, z0 + 1, z0 - P.SSR_PLATE[2] + 0.5) for q, _ in taps[2:4]]
    screws += [bolt("z", c, 4.0, M4_HEAD, z0 + P.SSR_FINS["base"], z0 - P.SSR_PLATE[2] + 0.5) for c in fin_taps]
    out.append(L.part("ssr_plate_screws", "electronics", compound(screws), "zinc_steel", "bought", note="Into tapped holes in the SSR plate"))

    # Contactor. Its flange is on the divider and its tabs point to the rear.
    x0, x1, y0, y1, z0, z1 = item_box("contactor")
    xc, zc = P.CONTACTOR_AT
    length, deep, ft = P.CONTACTOR_BODY
    c = [L.rrect("y", (xc, zc), length, z1 - z0, 1.5, (y0, y0 + deep)), L.box(x0, x1, y0, y0 + ft, zc - 7, zc + 7)]
    c += [L.box(xc - 19 - 3.15, xc - 19 + 3.15, y0 + deep - 1, y1, zc + a * 8 - 0.4, zc + a * 8 + 0.4) for a in (-1, 1)]
    c += [L.box(xc + u - 0.4, xc + u + 0.4, y0 + deep - 1, y1, zc + a * 11 - 3.15, zc + a * 11 + 3.15) for a in (-1, 1) for u in (8, 20)]
    c = L.cut_all(L.fuse_all(c), [L.cyl("y", (xc + a * P.CONTACTOR_HOLES[0] / 2, zc), P.CONTACTOR_HOLES[1], (y0 - 1, y0 + ft + 1)) for a in (-1, 1)])
    out.append(item("contactor", c, "plastic_white"))
    x0, x1, y0, y1, z0, z1 = item_box("contactor_sense")
    out.append(item("contactor_sense", L.box(x0, x1, y0, y1, z0, z1), "plastic_white"))

    # Safety relay on its side. The DIN rail stands upright on the divider.
    x0, x1, y0, y1, z0, z1 = item_box("safety_relay")
    yc, zc, foot = (y0 + y1) / 2, (z0 + z1) / 2, x0 + P.DIN_H
    hat = [(6.5, -17.5), (6.5, -12.5), (0, -12.5), (0, 12.5), (6.5, 12.5), (6.5, 17.5),
           (7.5, 17.5), (7.5, 11.5), (1, 11.5), (1, -11.5), (7.5, -11.5), (7.5, -17.5)]
    rail = L.prism("z", [(x0 + a, yc + b) for a, b in hat], (zc - 18, zc + 18))
    rail = L.cut_all(rail, [L.cyl("x", (yc, z), P.M4_CLEAR, (x0 - 1, x0 + 2)) for z in (42.0, 60.0)])
    out.append(L.part("din_rail", "electronics", rail, "zinc_steel", "bought", note="36 long, upright. The relay needs an end stop"))
    socket = L.fuse_all([L.box(foot, foot + 28, y0, y1, z0, z1), L.box(foot, foot + 42, yc - 24, yc + 24, z0, z1),
                         L.rrect("x", (yc, zc), 29, 13, 1, (foot + 41, x1))])
    socket = L.cut_all(socket, [L.cyl("x", (yc + b * v, zc + a * 4), 4.5, (xt - 5, xt + 1)) for a in (-1, 1)
                                for b in (-1, 1) for v, xt in ((32, foot + 28), (19, foot + 42))])
    out.append(item("safety_relay", socket, "plastic_white"))

    # Ground bar and mains terminal block.
    x0, x1, y0, y1, z0, z1 = item_box("ground_bar")
    xc = (x0 + x1) / 2
    ys = [y0 + 11 + i * 8 for i in range(7)]
    bar = L.fuse_all([L.box(x0, x1, y0, y1, z0 + 5, z1 - 3), L.box(x0, x1, y0, y0 + 7, z0, z0 + 6),
                      L.box(x0, x1, y1 - 7, y1, z0, z0 + 6)] + [L.cyl("z", (xc, y), 5.5, (z1 - 4, z1)) for y in ys])
    bar = L.cut_all(bar, [L.cyl("x", (y, z0 + 8.5), 4, (x0 - 1, x1 + 1)) for y in ys]
                    + [L.box(xc - 3, xc + 3, y - 0.5, y + 0.5, z1 - 1.5, z1 + 1) for y in ys])
    out.append(item("ground_bar", bar, "zinc_steel"))

    x0, x1, y0, y1, z0, z1 = item_box("mains_terminal_block")
    yc, n = (y0 + y1) / 2, 6
    pitch = (x1 - x0) / n
    block = L.fuse_all([L.box(x0, x1, y0, y1, z0, z1 - 8)] + [
        L.box(max(x0, x0 + i * pitch - 1), min(x1, x0 + i * pitch + 1), y0, y1, z0, z1) for i in range(n + 1)])
    block = L.cut_all(block, [L.cyl("z", (x0 + (i + 0.5) * pitch, yc + a * 6), 6, (z1 - 11, z1)) for i in range(n)
                              for a in (-1, 1)])
    out.append(item("mains_terminal_block", block, "plastic_black", note="Six ways, 15 A or more. No part chosen"))

    # Bay fans. Each hub is a guess.
    size, deep, pitch, hole = P.BAY_FAN
    for i, y in enumerate(P.BAY_FAN_Y, 1):
        x0, x1, *_ = item_box(f"bay_fan_{i}")
        c = (y, P.BAY_FAN_Z)
        frame = L.rrect("x", c, size, size, 2.5, (x0, x1)).cut(L.cyl("x", c, P.BAY_FAN_HOLE_D, (x0 - 1, x1 + 1)))
        frame = L.cut_all(frame, [L.cyl("x", (y + a * pitch / 2, c[1] + b * pitch / 2), hole, (x0 - 1, x1 + 1)) for a in (-1, 1) for b in (-1, 1)])
        strut = [L.box(x1 - 2, x1, y - 19.5, y + 19.5, c[1] - 1, c[1] + 1), L.box(x1 - 2, x1, y - 1, y + 1, c[1] - 19.5, c[1] + 19.5)]
        blades = []
        for k in range(7):
            b = L.box(x0 + 4, x1 - 5, y + 9, y + 18, c[1] - 0.6, c[1] + 0.6)
            b.rotate(App.Vector((x0 + x1) / 2, y, c[1]), App.Vector(0, 1, 0), 30)
            b.rotate(App.Vector(0, *c), App.Vector(1, 0, 0), 360 / 7 * k)
            blades.append(b)
        out.append(item(f"bay_fan_{i}", L.fuse_all([frame, L.cyl("x", c, 22.0, (x0 + 2, x1))] + strut + blades), "plastic_black"))

    out.append(control_leads())
    out += boards()
    out += rear_wall_parts()
    return out


def control_leads():
    """The low-voltage wires on the mains side: relay coil, SSR input and contactor state.

    One sleeve passes the divider. It splits into three branches. Each stays
    away from the mains terminals. The branch diameters differ a little, because
    coaxial tubes of the same diameter give a bad mesh.
    """
    _, _, y, z, d = next(g for g in P.DIVIDER_GROMMETS if g[0] == "relay_coil")
    x, high = P.DIVIDER_X + P.T + 18.0, 63.2                   # above the fins, below the top of the SSR
    relay, sense, ssr = item_box("safety_relay"), item_box("contactor_sense"), item_box("ssr")
    branch = d - 4.0
    sx, cx = P.SSR_AT[0], (sense[0] + sense[1]) / 2
    shape = L.fuse_all([
        L.cyl("x", (y, z), d - 2.0, (P.DIVIDER_X - 12.0, x)),
        L.tube_path([(x - 1, y, z), (-16.0, y, z), (-16.0, relay[3] + 0.5, z)], branch, 7.0),
        L.tube_path([(x - 1, y, z), (x + 14, y, z), (x + 34, y, high), (sx, y, high), (sx, ssr[2] - 1.0, high)], branch - 0.4, 6.0),
        L.tube_path([(sx - 20, y, high), (cx, y, high), (cx, y, sense[5] - 6), (cx, sense[3] + 0.5, sense[5] - 6)], branch - 0.8, 7.0)])
    return L.part("control_lead_lv", "electronics", shape, "cable_black", "bought",
                  note="Low-voltage wires on the mains side, in a second sleeve rated 600 V and 200 C. Tie them away from every mains terminal")


SSR_FLANGE = 6.0                    # height of the SSR's base under its screw heads. GUESS


def boards():
    out, posts, nylon, pads = [], [], [], []
    fz = P.TRAY_Z1

    def post(x, y, h):
        posts.append(L.cyl("z", (x, y), 5.5, (fz, fz + h)))

    # Control board. The model's mains end is at its low Y, so it is turned half a turn.
    i = P.BAY_ITEMS["control_board"]
    (cx, cy, _), (w, d, t) = i["pos"], P.CONTROL_BOARD
    z = fz + P.CONTROL_BOARD_STANDOFF

    def blk(a0, a1, b0, b1, h0, h1):      # sizes in the board's own axes
        return L.box(cx + w / 2 - a0, cx + w / 2 - a1, cy + d / 2 - b0, cy + d / 2 - b1, z + h0, z + h1)
    pcb = L.cut_all(blk(0, w, 0, d, 0, t), [L.cyl("z", (cx + w / 2 - 5, cy + d / 2 - 95), 3.2, (z - 1, z + 3))])
    shape = L.fuse_all([pcb, blk(17.2, 42.6, 0, 45.6, t, P.CONTROL_BOARD_H[0]), blk(14.6, 35.5, 46.5, 99.5, 12.6, 14.3),
                        blk(16, 18.5, 47, 99, t, 12.7), blk(31.6, 34.1, 47, 99, t, 12.7), blk(2.3, 13.8, 42.3, 53.8, t, 5.8),
                        blk(6.2, 11.8, 2, 38, t, 10.5)])
    m = [[-1, 0, 0, cx + w / 2], [0, -1, 0, cy + d / 2], [0, 0, 1, z], [0, 0, 0, 1]]
    out.append(item("control_board", shape, "pcb_green", asset="vendor/gaggiaboard_v3.stl", matrix=m))
    for a in (-1, 1):
        for b in (-1, 1):
            post(cx + a * (w / 2 - 5), cy + b * (d / 2 - 5), P.CONTROL_BOARD_STANDOFF)
    nylon += [posts.pop(i) for i in (3, 1)]                     # the two posts at the 120 VAC end

    # Cover over the mains end. Its front is a thin insulating sheet between the supply and the
    # BlackPill, with a slot that fits around the board and the one part that crosses the line.
    x0, x1, y1 = cx - w / 2 - 4, cx + w / 2 + 4, cy + d / 2 + 4
    front, thin = cy + d / 2 - COVER_LINE, 0.5
    top = z + P.CONTROL_BOARD_H[0] + 5
    cover = L.box(x0, x1, front, y1, fz, top).cut(L.box(x0 + 2, x1 - 2, front + thin, y1 - 2, fz - 1, top - 2))
    grommet = next(g for g in P.DIVIDER_GROMMETS if g[0] == "board_mains")[2:]
    cover = L.cut_all(cover, [
        L.cyl("x", grommet[:2], grommet[2] - 2.0, (x1 - 3, x1 + 1)),
        L.box(cx - w / 2 - 0.4, cx + w / 2 + 0.4, front - 1, front + 1, z - P.CONTROL_BOARD_H[1] - 0.3, z + t + 0.3),
        L.box(cx + w / 2 - 14.2, cx + w / 2 - 1.9, front - 1, front + 1, z, z + 6.2)])
    out.append(L.part("control_board_cover", "electronics", cover, "plastic_black", "bought",
                      note="Closed insulating cover over the 120 VAC end. Flame-rated plastic. The front has a slot for the board only"))
    sheet = L.box(x0 + 2.2, x1 - 2.2, front + 1, y1 - 2.2, fz, fz + 0.5)
    sheet = L.cut_all(sheet, [L.cyl("z", (cx + a * (w / 2 - 5), cy + d / 2 - 5), 6.5, (fz - 1, fz + 2)) for a in (-1, 1)])
    out.append(L.part("control_board_insulator", "electronics", sheet, "plastic_white", "bought",
                      note="Insulating sheet on the tray under the 120 VAC end"))
    out.append(L.part("control_board_standoffs_mains", "electronics", compound(nylon), "plastic_white", "bought",
                      note="Two nylon posts under the 120 VAC end. Do not use metal here"))
    sleeve = L.cyl("x", grommet[:2], grommet[2] - 2.0, (x1 - 8, P.DIVIDER_X + P.T + 10))
    out.append(L.part("board_mains_sleeve", "electronics", sleeve, "cable_black", "bought",
                      note="Holds the 120 VAC supply wires from the mains side to inside the cover. Fill its ends with silicone, so that no air passes"))

    # Thermocouple reader, from its own CAD file. A quarter turn puts the sockets at the rear.
    (cx, cy, _), (w, d, _) = P.BAY_ITEMS["tc_reader"]["pos"], P.TC_READER
    z = fz + P.TC_READER_STANDOFF
    reader = Part.read(os.path.join(P.HERE, "vendor/tc_reader.step"))      # the board spans X 100 to 151, Y -134 to -60
    m = [[0, 1, 0, cx + 97.0], [-1, 0, 0, cy + w / 2 + 100.0], [0, 0, 1, z], [0, 0, 0, 1]]
    move = App.Matrix(*[v for row in m for v in row])
    solids = []
    for s in reader.Solids:
        s = s.copy()
        s.transformShape(move, True)
        solids.append(s)
    out.append(item("tc_reader", Part.makeCompound(solids), "pcb_green", asset="vendor/tc_reader.step", matrix=m))
    for a in (-1, 1):
        for b in (-1, 1):
            post(cx + a * P.TC_READER_HOLES[1] / 2, cy + b * P.TC_READER_HOLES[0] / 2, P.TC_READER_STANDOFF)

    # USB isolator. The host port faces the rear and the USB-A socket faces the front.
    x0, x1, y0, y1, _, z1 = item_box("usb_isolator")
    cx, z, ln = (x0 + x1) / 2, fz + P.USB_ISO_STANDOFF, ISO_L
    yc = y1 - ln / 2
    holes = [(cx + a * P.USB_ISO_HOLES[0] / 2, yc + b * P.USB_ISO_HOLES[1] / 2) for a in (-1, 1) for b in (-1, 1)]
    iso = L.cut_all(L.box(x0, x1, y1 - ln, y1, z, z + 1.6), [L.cyl("z", c, P.USB_ISO_HOLES[2], (z - 1, z + 3)) for c in holes])
    usb = L.box(cx - 6.5, cx + 6.5, y0, y0 + 14, z + 1.6, z1).cut(L.box(cx - 5.7, cx + 5.7, y0 - 1, y0 + 10, z + 3.8, z1 - 0.8))
    iso = L.fuse_all([iso, usb, L.box(cx - 4, cx + 4, y1 - 6, y1, z + 1.6, z + 5.5),
                      L.box(cx - 4, cx + 4, yc - 5, yc + 5, z + 1.6, z + 4)])
    out.append(item("usb_isolator", iso, "pcb_green"))
    for c in holes:
        post(*c, P.USB_ISO_STANDOFF)

    # Two small boards on pads.
    x0, x1, y0, y1, z0, z1 = item_box("level_shifter")
    cx, cy, z = (x0 + x1) / 2, (y0 + y1) / 2, z0 + BOARD_PAD
    out.append(item("level_shifter", L.fuse_all([L.box(x0, x1, y0, y1, z, z + 1.6)] + [
        L.box(cx + a * 5.08 - 1.27, cx + a * 5.08 + 1.27, cy - 7.6, cy + 7.6, z + 1.5, z1) for a in (-1, 1)]), "pcb_green"))
    pads.append(L.box(x0 + 1, x1 - 1, y0 + 2, y1 - 2, z0, z))
    x0, x1, y0, y1, z0, z1 = item_box("boost_converter")
    cx, cy, z = (x0 + x1) / 2, (y0 + y1) / 2, z0 + BOARD_PAD
    out.append(item("boost_converter", L.fuse_all([
        L.box(x0, x1, y0, y1, z, z + 1.6), L.rrect("z", (cx, cy), 12, 12, 2, (z + 1.5, z + 8)),
        L.cyl("z", (cx - 15, cy), 8, (z + 1.5, z1)), L.cyl("z", (cx + 15, cy), 8, (z + 1.5, z1))]), "pcb_green"))
    pads.append(L.box(x0 + 2, x1 - 2, y0 + 2, y1 - 2, z0, z))

    # Watchdog perfboard: a hole grid, one chip and a few parts.
    (w, d, t), (cx, cy, _) = WATCHDOG["size"], P.BAY_ITEMS["watchdog_board"]["pos"]
    z, q = fz + WATCHDOG["standoff"], WATCHDOG["hole_in"]
    corners = [(cx + a * (w / 2 - q), cy + b * (d / 2 - q)) for a in (-1, 1) for b in (-1, 1)]
    grid = [L.cyl("z", (cx + 2.54 * (i - 7), cy + 2.54 * (j - 10)), 1.0, (z - 1, z + 3)) for i in range(15) for j in range(21)]
    wd = L.cut_all(L.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, z + t),
                   grid + [L.cyl("z", c, 3.2, (z - 1, z + 3)) for c in corners])
    wd = L.fuse_all([wd, L.box(cx - 3.2, cx + 3.2, cy - 5, cy + 5, z + t, z + 6),
                     L.cyl("z", (cx + 12, cy + 8), 6.3, (z + t, z + t + 11)), L.cyl("z", (cx - 12, cy + 8), 6.3, (z + t, z + t + 11)),
                     L.box(cx - 15, cx + 15, cy - 26, cy - 18, z + t, z + 10)])
    out.append(item("watchdog_board", wd, "pcb_green"))
    for c in corners:
        post(*c, WATCHDOG["standoff"])

    out.append(L.part("board_standoffs", "electronics", compound(posts), "zinc_steel", "bought",
                      note="The control board has one hole. Its other three posts are only supports"))
    out.append(L.part("board_pads", "electronics", compound(pads), "rubber_black", "bought"))
    return out


def rear_wall_parts():
    """Fittings in the rear panel and its adapter plates. Each passes through a cut in REAR_CUTS."""
    out = []

    def add(name, shape, material="plastic_black", **k):
        out.append(L.part(name, "electronics", shape, material, "bought", **k))

    # Cord entry. The cord runs down to the bench.
    x, z, d, y0, y1 = rear_cut("cord")
    depth = P.REAR_BODIES["cord"][2]
    relief = L.fuse_all([L.cyl("y", (x, z), d - 0.3, (y0 - depth, y1 + 1)), L.cone("y", (x, z), d + 3.5, d - 1, (y1, y1 + 7))])
    add("cord_strain_relief", relief.cut(L.cyl("y", (x, z), P.CORD_D, (y0 - depth - 1, y1 + 8))))
    low = P.GROUND_Z + P.CORD_D / 2
    add("power_cord", L.tube_path([(x, y0 - depth - 8, z), (x, y1 + 45, z), (x, y1 + 45, low), (x, y1 + 130, low)], P.CORD_D, 20), "cable_black")

    # Main switch: a two-pole rocker.
    x, z, size, y0, y1 = rear_cut("main_switch")
    (bw, bh), dep = P.MAIN_SWITCH_BEZEL, P.MAIN_SWITCH_DEPTH
    bezel = L.rrect("y", (x, z), bw, bh, 1.5, (y1, y1 + 2)).cut(L.box(x - 8.5, x + 8.5, y1 + 1, y1 + 3, z - 12.5, z + 12.5))
    rocker = L.prism("x", [(y1 + 0.5, z - 12), (y1 + 5, z - 12), (y1 + 2, z), (y1 + 3, z + 12), (y1 + 0.5, z + 12)], (x - 8, x + 8))
    tabs = [L.box(x + a * 6 - 0.4, x + a * 6 + 0.4, y0 - dep, y0 - dep + 11, z + b * 7 - 3, z + b * 7 + 3) for a in (-1, 1) for b in (-1, 1)]
    add("main_switch", L.fuse_all([bezel, rocker, L.rrect("y", (x, z), size[0] - 0.4, size[1] - 0.4, 1.0, (y0 - dep + 10, y1 + 0.5))] + tabs))

    # Main breaker.
    x, z, d, y0, y1 = rear_cut("breaker")
    w, h, t = P.BREAKER
    add("main_breaker", L.fuse_all([
        L.rrect("y", (x, z), w, h, 2, (y0 - t, y0)), L.cyl("y", (x, z), d - 0.2, (y0 - 1, y1 + 7)),
        hexagon("y", (x, z), 14.3, (y1, y1 + 2.5)), L.cyl("y", (x, z), 7, (y1 + 6, y1 + 11))] + [
        L.box(x + a * 9 - 3.2, x + a * 9 + 3.2, y0 - P.BREAKER_DEPTH, y0 - t + 1, z - 0.4, z + 0.4) for a in (-1, 1)]))

    # Fuse holders. The flange is outside and the nut is inside.
    for name in ("fuse_control", "fuse_fan"):
        x, z, d, y0, y1 = rear_cut(name)
        cap = L.cyl("y", (x, z), P.FUSE_CAP_D - 2, (y1 + 1, y1 + 5)).cut(L.box(x - 5, x + 5, y1 + 4, y1 + 6, z - 0.6, z + 0.6))
        add(name, L.fuse_all([
            L.cyl("y", (x, z), P.FUSE_CAP_D, (y1, y1 + 1.5)), cap, L.cyl("y", (x, z), d - 0.3, (y0 - P.FUSE_DEPTH + 8, y1 + 1)),
            hexagon("y", (x, z), P.FUSE_CAP_D * 0.85, (y0 - 4, y0)),
            L.box(x - 0.4, x + 0.4, y0 - P.FUSE_DEPTH, y0 - P.FUSE_DEPTH + 9, z - 3, z + 3)]))

    # High-limit thermostat, on its side. Only the reset knob is outside.
    x, z, d, y0, y1 = rear_cut("high_limit_reset")
    h, w, depth = P.HIGH_LIMIT
    front = y0 - (depth - HIGH_LIMIT_OUT - (y1 - y0) - 10.0)        # the terminals take 10
    add("high_limit_thermostat", L.fuse_all([
        L.rrect("y", (x, z), w, h, 2, (front, y0)), L.cyl("y", (x, z), d - 0.5, (y0 - 1, y1 + 4)),
        L.cyl("y", (x, z), P.HIGH_LIMIT_KNOB, (y1 + 3.5, y1 + HIGH_LIMIT_OUT))] + [
        L.box(x + 11.6, x + 12.4, front - 10, front + 1, z + a * 9 - 3, z + a * 9 + 3) for a in (-1, 1)]),
        "zinc_steel", note="Manual reset. The Selco CAP-MR is a candidate, not a chosen part")

    x, z, size, y0, y1 = rear_cut("usb")
    w, h, depth = P.USB_JACK
    add("usb_jack", L.fuse_all([L.rrect("y", (x, z), w - 0.4, h - 0.4, 1.0, (y0 - depth, y1 + 0.2)), L.rrect("y", (x, z), w + 2, h + 2, 1.0, (y1, y1 + 1.0))]).cut(
        L.box(x - 1.6, x + 1.6, y0 - 4, y1 + 2, z - 4, z + 4)), "zinc_steel", note="Panel socket on a short cable to the isolator. No part chosen")
    return out


HIGH_LIMIT_OUT = 12.0                                           # knob face, outside the wall


# ================================================================ chamber
def chamber():
    out = []

    def sheet(name, s, origin, u, v, **k):
        out.append(L.sheet_part(name, "chamber", s, origin, u, v, **k))

    def rod(name, shape, **k):
        out.append(L.part(name, "chamber", shape, "stainless_rod", "bought", **k))

    # Baffle plate, collar and intake shield. The sheets face the door.
    zc, hw, hh = P.CHAMBER_ZC, P.BAFFLE_W / 2, P.BAFFLE_H / 2
    od, wall, ln = P.BAFFLE_COLLAR
    s = L.Sheet("ss304_16ga", P.FAN_X - hw, P.FAN_X + hw, zc - hh, zc + hh, "baffle")
    s.hole(P.FAN_X, P.FAN_Z, od - 2 * wall)
    for x, z in P.BAFFLE_STANDOFFS + P.SHIELD_STANDOFFS:
        s.hole(x, z, P.M4_CLEAR)
    for edge in "NS":
        s.flange(edge, P.BAFFLE_FLANGE)
    sheet("baffle", s, (0, P.BAFFLE_Y1, 0), X, Z, note="Blocks direct infrared. Air enters at the center and leaves at the edges")
    sw, sh = P.BAFFLE_SHIELD
    s = L.flat_plate("ss304_16ga", P.FAN_X - sw / 2, P.FAN_X + sw / 2, P.FAN_Z - sh / 2, P.FAN_Z + sh / 2, "baffle_shield")
    for x, z in P.SHIELD_STANDOFFS:
        s.hole(x, z, P.M4_CLEAR)
    sheet("baffle_shield", s, (0, P.BAFFLE_SHIELD_Y1, 0), X, Z)
    rod("baffle_collar", tube("y", (P.FAN_X, P.FAN_Z), od, wall, (P.BAFFLE_Y1, P.BAFFLE_Y1 + ln)),
        note="Weld to the rear face of the baffle")
    back = P.CHAMBER_Y1 + P.CHAMBER_T
    posts = [L.fuse_all([L.cyl("y", c, P.STANDOFF_D, (P.BAFFLE_Y1, P.CHAMBER_Y1)),
                         bolt("y", c, 4.0, M4_HEAD, P.BAFFLE_Y0, back + 5.0, M4_NUT, back)]) for c in P.BAFFLE_STANDOFFS]
    posts += [L.fuse_all([L.cyl("y", c, P.STANDOFF_D, (P.BAFFLE_SHIELD_Y1, P.BAFFLE_Y0)),
                          bolt("y", c, 4.0, M4_HEAD, P.BAFFLE_SHIELD_Y0, P.BAFFLE_Y1 + 5.0, M4_NUT, P.BAFFLE_Y1)])
              for c in P.SHIELD_STANDOFFS]
    rod("baffle_standoffs", compound(posts))

    # Crossbars. The rails slide in the slots.
    for name, yc in zip(("crossbar_front", "crossbar_rear"), P.CROSSBAR_Y):
        s = L.Sheet("ss304_16ga", -P.CROSSBAR_L / 2, P.CROSSBAR_L / 2, -P.CROSSBAR_W / 2, P.CROSSBAR_W / 2, name)
        for sx in (-1, 1):
            s.slot(sx * sum(P.RAIL_SLOT_X) / 2, 0, P.RAIL_SLOT_X[1] - P.RAIL_SLOT_X[0] + P.RAIL_SLOT_W, P.RAIL_SLOT_W)
        for edge in "NS":
            leg, (nw, nd) = s.flange(edge, P.CROSSBAR_H), P.CROSSBAR_NOTCH
            for sx in (-1, 1):              # the notch is open at the bar's end
                u0, u1 = sx * (P.RACK_WIRE_X - nw / 2), sx * (P.CROSSBAR_L / 2 + 1)
                leg.poly([(u0, P.CROSSBAR_H - nd), (u1, P.CROSSBAR_H - nd), (u1, P.CROSSBAR_H + 1), (u0, P.CROSSBAR_H + 1)])
        sheet(name, s, (0, yc, P.CROSSBAR_TOP), X, DOWN_Y)

    # Board rails. The web is the root, the ledge bends in and the foot bends out.
    y0, y1 = P.BOARD_YC - P.RAIL_L / 2, P.BOARD_YC + P.RAIL_L / 2
    stop_z = P.CROSSBAR_TOP + P.RAIL_H / 2          # center of the web
    screws = []
    for name, sx in (("board_rail_left", -1), ("board_rail_right", 1)):
        # n points outward: +X on the right rail and -X on the left rail.
        u = sx                                      # local u is sx * Y, so that u x Z = sx * X
        a, b = sorted((u * y0, u * y1))
        s = L.Sheet("ss304_16ga", a, b, P.CROSSBAR_TOP, P.BOARD_Z0, name)
        s.flange("N", P.RAIL_LEDGE, up=False)
        foot = s.flange("S", P.RAIL_FOOT, up=True)
        for yc in P.CROSSBAR_Y:
            foot.hole(u * yc, P.RAIL_FOOT_SCREW_V, P.M4_CLEAR)
            under, (nx, ny, nz) = P.CROSSBAR_TOP - P.SS_T, NUT_PLATE
            screws.append(L.fuse_all([
                bolt("z", (sx * P.RAIL_FOOT_SCREW_X, yc), 4.0, M4_HEAD, P.CROSSBAR_TOP + P.SS_T, under - 5.0),
                L.box(sx * P.RAIL_FOOT_SCREW_X - nx / 2, sx * P.RAIL_FOOT_SCREW_X + nx / 2, yc - ny / 2, yc + ny / 2, under - nz, under)]))
        for dy in STOP_DY:
            s.hole(u * (P.BOARD_YC + dy), stop_z, P.M3_CLEAR)
        sheet(name, s, (sx * P.RAIL_WEB_X, 0, 0), (0, u, 0), Z)

    # Stops. They rise past the ledge, so the board cannot slide off sideways.
    n = 0
    for sx in (-1, 1):
        for dy in STOP_DY:
            n += 1
            y, face = P.BOARD_YC + dy, sx * (P.RAIL_WEB_X + P.SS_T)
            s = L.flat_plate("ss304_16ga", -STOP_W / 2, STOP_W / 2, P.CROSSBAR_TOP + 5.5, P.BOARD_Z0 + STOP_RISE)
            s.hole(0, stop_z, P.M3_CLEAR)
            sheet(f"board_stop_{n}", s, (face, y, 0), (0, sx, 0), Z)
            screws.append(bolt("x", (y, stop_z), 3.0, M3_HEAD, face + sx * P.SS_T, sx * (P.RAIL_WEB_X - 3.0), M3_NUT,
                               sx * P.RAIL_WEB_X))
    rod("rail_screws", compound(screws), note="Four M4 rail screws and four M3 stop screws. The nut plates cannot turn between the crossbar legs")
    (cd, cw), wz = P.FRAME_COLLAR, P.RACK_Z[0] - P.RACK_WIRE_D / 2
    rod("frame_collars", compound([L.cyl("y", (sx * P.RACK_WIRE_X, wz), cd, (y - cw / 2, y + cw / 2)).cut(
        L.cyl("y", (sx * P.RACK_WIRE_X, wz), P.RACK_WIRE_D + 0.1, (y - cw, y + cw))) for sx in (-1, 1) for y in P.FRAME_COLLAR_Y]),
        note="Stainless shaft collars on the lowest guide wires. They stop the frame from sliding toward the door")
    out.append(sample_board())
    out += probes()
    return out


TC_LEAD_X = -150.0                  # end of the modeled leads, on the low-voltage side
NUT_PLATE = (12.0, 23.0, 3.0)       # tapped M4
STOP_DY, STOP_W, STOP_RISE = (-35.0, 35.0), 10.0, 4.0


def sample_board():
    """A generic board with rows of plain blocks in place of real parts."""
    (w, d, t), z = P.SHOW["size"], P.BOARD_Z0
    front, top = P.BOARD_YC - d / 2, z + t
    solids = [L.box(-w / 2, w / 2, front, front + d, z, top)]
    for y0, y1, wide, space, h in BOARD_ROWS:
        pitch = wide + space
        n = int((w - 2 * BOARD_MARGIN + space) // pitch)
        for i in range(n):
            x = (i - (n - 1) / 2) * pitch
            solids.append(L.box(x - wide / 2, x + wide / 2, front + y0, front + y1, top, top + h))
    return L.part("sample_board", "chamber", L.fuse_all(solids), "pcb_green", "bought", note="Generic board. It is not a real design")


def probes():
    """Thermocouples, their clip, and the high-limit bulb and capillary."""
    out = []
    wall, zt = -P.CHAMBER_XR, P.TC_PORT[2]
    d = 2.0                                                     # braided lead
    out_x = P.TC_LEAD_AT[0]
    leads = []
    for name, bead, s in (("air_thermocouple", P.AIR_TC, -1), ("check_thermocouple", P.CHECK_TC, 1)):
        y = P.TC_PORT[1] + s * 1.4
        lead = L.tube_path([(bead[0] - 0.4, bead[1], bead[2]), (bead[0] - 5, bead[1], bead[2]), (bead[0] - 14, y, zt),
                            (out_x + s * 1.6, y, zt), (out_x + s * 1.6, y, 48.0 + s * 1.6), (out_x + s * 1.6, 246.0 + s * 1.6, 48.0 + s * 1.6),
                            (TC_LEAD_X, 246.0 + s * 1.6, 48.0 + s * 1.6)], d, 5.0)
        ball = Part.makeSphere(P.TC_BEAD_D / 2, App.Vector(*bead))
        leads.append(L.part(name, "chamber", compound(lead, ball.cut(lead)), "fiberglass", "bought"))
    out += leads

    # Clip: a foot on the left wall and a loop around both leads. It is 14 from the beads.
    y0, y1 = P.TC_PORT[1] - 5.0, P.TC_PORT[1] + 5.0
    a, b = wall + 2.0, wall + 10.0
    clip = L.fuse_all([
        L.box(wall, wall + 1.0, y0, y1, zt - 22, zt - 6), L.box(wall, b, y0, y1, zt - 7, zt - 6),
        L.box(b - 1, b, y0, y1, zt - 7, zt - 1), L.box(a, b, y0, y1, zt - 2, zt - 1),
        L.box(a, b, y0, y1, zt + 1, zt + 2), L.box(a, b, y0, y0 + 1, zt - 2, zt + 2), L.box(a, b, y1 - 1, y1, zt - 2, zt + 2)])
    clip = clip.cut(L.cyl("x", P.TC_CLIP_RIVET, P.WARN_RIVET_HOLE_D, (wall - 1, wall + 2)))
    out.append(L.part("thermocouple_clip", "chamber", clip, "stainless_rod", "bought"))

    # High-limit bulb, held off the rear wall by two clips above the grille.
    bd, bl = P.BULB
    bx, by, bz = P.BULB_POS
    parts = [L.cyl("x", (by, bz), bd, (bx - bl / 2, bx + bl / 2))]
    for x, hz in P.BULB_CLIP_RIVETS:
        parts.append(L.fuse_all([
            tube("x", (by, bz), bd + 2.4, 1.2, (x - 3, x + 3)), L.box(x - 3, x + 3, by + bd / 2 + 0.6, P.CHAMBER_Y1, bz - 0.6, bz + 0.6),
            L.box(x - 3, x + 3, P.CHAMBER_Y1 - 1, P.CHAMBER_Y1, bz - 0.6, bz + 12)]).cut(
            L.cyl("y", (x, hz), P.WARN_RIVET_HOLE_D, (P.CHAMBER_Y1 - 2, P.CHAMBER_Y1 + 1))))
    out.append(L.part("high_limit_bulb", "chamber", compound(parts), "stainless_rod", "bought",
                      note="Behind the baffle, ahead of the element. The clips hold it off the wall"))
    skin = P.CHAMBER_T
    rivets = [rivet("y", c, P.CHAMBER_Y1 - 1, P.CHAMBER_Y1 + skin) for c in P.BULB_CLIP_RIVETS]
    rivets.append(rivet("x", P.TC_CLIP_RIVET, wall + 1.0, wall - skin))
    out.append(L.part("clip_rivets", "chamber", compound(rivets), "stainless_rod", "bought",
                      note="Three 1/8 inch 304 blind rivets. Two hold the bulb clips and one holds the thermocouple clip"))
    out.append(L.part("high_limit_capillary", "chamber", L.tube_path(capillary_path(), P.CAPILLARY[0], 15.0), "stainless_rod",
                      "bought", note="Coil the slack behind the chamber, so the rear panel can come away. Do not kink it"))
    return out


def tc_lead_centers():
    """X and Y of both thermocouple leads where they run down beside the insulation."""
    x, y = P.TC_LEAD_AT
    return [(x + s * 1.6, y + s * 1.4) for s in (-1, 1)]


def capillary_path():
    bx, by, bz = P.BULB_POS
    px, py, pz = P.BULB_PORT
    x, z, _, rear_in, _ = rear_cut("high_limit_reset")
    gx, gy = sum(P.SHIELD_NOTCH[:2]) / 2, P.SHIELD_NOTCH[2] + 9.0
    return [(bx + P.BULB[1] / 2, by, bz), (px, by, bz), (px, py + 18, pz), (px + 20, gy - 40, pz - 40), (px + 20, gy - 40, 125.0),
            (gx, gy, 105.0), (gx, gy, z), (x + P.HIGH_LIMIT[1] / 2, gy, z)]


# ================================================================ door switches
def side_screw(center, sheet):
    """An M4 screw through a sheet on the oven or door side, with its rivet nut behind the skin."""
    side, (d, ln) = P.BODY_W / 2, P.M4_RIVNUT
    return L.fuse_all([bolt("x", center, 4.0, M4_HEAD, side + sheet, side - ln + 1.0), L.cyl("x", center, d, (side - ln, side))])


def door_switches():
    out = []

    def sheet(name, s, origin, u, v, **k):
        out.append(L.sheet_part(name, "door_switch", s, origin, u, v, **k))

    side = P.BODY_W / 2
    screws = []

    # Striker on the door's right edge.
    y1, (z0, z1) = P.STRIKER_Y, P.STRIKER_Z
    gap = P.STRIKER_GAP
    s = L.Sheet("ss304_16ga", P.STRIKER_LEG_Y0, y1, z0, z1, "door_striker")
    s.flange("E", P.STRIKER_X1 - side - gap)
    for y, z in P.STRIKER_SCREWS:
        s.hole(y, z, P.M4_CLEAR)
    sheet("door_striker", s, (side + gap, 0, 0), Y, Z, pose=L.door_pose(),
          note="Moves with the door. The leg covers the door gap beside the switches and carries the wing behind it")
    out.append(L.part("door_striker_washers", "door_switch", compound([tube("x", c, 9.0, 2.2, (side, side + gap)) for c in P.STRIKER_SCREWS]),
                      "stainless_rod", "bought", pose=L.door_pose(), note="They keep the striker off the side of the body"))
    out.append(L.part("door_striker_screws", "door_switch", compound([side_screw(c, gap + P.SS_T) for c in P.STRIKER_SCREWS]),
                      "stainless_rod", "bought", pose=L.door_pose(), note="M4, into rivet nuts between the door's vent slots"))

    # Bracket. The plate is the root. The leg stops below the first switch hole, which is close to the corner.
    pz0, pz1 = P.DS_BRACKET_Z
    leg_top = P.DS_LEG_TOP
    s = L.Sheet("crs_16ga", -P.DS_COVER_X1, -side, pz0, pz1, "door_switch_bracket")      # local u is -X, so n is +Y
    for x in P.DS_X:
        s.hole(-x, P.DS_Z, P.Z15_PANEL_HOLE)
    foot_x = P.DS_BARRIER_X - P.T / 2 + 12.4
    foot_z = (pz0 + 9.0, leg_top - 9.0)
    for z in foot_z:
        s.hole(-foot_x, z, P.M4_CLEAR)
        screws.append(bolt("y", (foot_x, z), 4.0, M4_HEAD, P.DS_PLATE_Y0, P.DS_PLATE_Y0 + 2 * P.T + 4.0, M4_NUT,
                           P.DS_PLATE_Y0 + 2 * P.T))
    leg = s.flange("E", P.DS_BRACKET_LEG, span=(pz0, leg_top))
    # The screw heads stay behind and below the switch body.
    for y, z in P.DS_LEG_SCREWS:
        leg.hole(z, y - P.DS_PLATE_Y0, P.M4_CLEAR)
        screws.append(side_screw((y, z), P.T))
    sheet("door_switch_bracket", s, (0, P.DS_PLATE_Y0, 0), (-1, 0, 0), Z, note="Ground this bracket")

    # Barrier between the switches. Its foot screws to the plate, under the switch nuts.
    s = L.Sheet("crs_16ga", P.DS_COVER_Y[0], P.DS_COVER_Y[1] - P.T - 1.0, pz0, pz1, "door_switch_barrier")
    foot = s.flange("W", 18.0, span=(pz0, leg_top))
    for z in foot_z:
        foot.hole(z, 12.4, P.M4_CLEAR)
    s.hole(P.DOOR_LEAD_Y, P.DOOR_LEAD_Z["door_lead_lv"], P.DOOR_LEAD_HOLE)
    sheet("door_switch_barrier", s, (P.DS_BARRIER_X - P.T / 2, 0, 0), Y, Z, note="Grounded through the bracket")

    # Cover. Local u is Z and local v is Y, so the flanges bend toward the oven.
    (cy0, cy1), (cz0, cz1) = P.DS_COVER_Y, P.DS_COVER_Z
    s = L.Sheet("crs_16ga", cz0, cz1, cy0, cy1, "door_switch_cover")
    s.flange("N", P.DS_COVER_X1 - side - 0.5)
    top, bottom = s.flange("E", P.DS_COVER_X1 - side), s.flange("W", P.DS_COVER_X1 - side)
    for flange, key in ((top, "top"), (bottom, "bottom")):
        ear = flange.flange("N", P.DS_EAR, span=P.DS_EAR_SPAN[key], up=False)
        for y, z in P.DS_EAR_SCREWS:
            if z == P.DS_EAR_Z[key]:
                ear.hole(y, P.DS_EAR_HOLE_V, P.M4_CLEAR)
    screws += [side_screw(c, P.T) for c in P.DS_EAR_SCREWS]
    sheet("door_switch_cover", s, (P.DS_COVER_X1, 0, 0), Z, Y, note="Covers the 120 VAC terminals. Two ears screw to the oven side")

    # Switches.
    ln, thick, deep = P.Z15_BODY
    bz0, bz1 = P.DS_BODY_Z
    y_front, base = P.DS_BODY_Y1 - deep, P.DS_THREAD_BASE_Y
    metal = []
    for name, x, note in zip(("door_switch_mains", "door_switch_lv"), P.DS_X, P.DS_NAMES):
        body = L.fuse_all([L.rrect("x", ((y_front + P.DS_BODY_Y1) / 2, (bz0 + bz1) / 2), deep, ln, 2, (x - thick / 2, x + thick / 2)),
                           L.cyl("y", (x, P.DS_Z), P.Z15_COLLAR_D, (base, y_front + 1))])
        far = P.DS_Z - P.Z15_PLUNGER_FAR
        body = L.cut_all(body, [L.cyl("x", (P.DS_HOLE_Y, far), P.Z15_HOLE_D, (x - 10, x + 10)),
                                L.slot("x", (P.DS_HOLE_Y, far + P.Z15_HOLE_PITCH), P.Z15_HOLE_D, P.Z15_HOLE_D + 0.8, (x - 10, x + 10))])
        out.append(L.part(name, "door_switch", body, "plastic_black", "bought", note=f"Omron Z-15GQ-B, {note}"))
        plate, (af, nut) = P.DS_PLATE_Y0, P.Z15_NUT
        tip, r = P.STRIKER_Y, P.Z15_PLUNGER[1]
        plunger = L.cyl("y", (x, P.DS_Z), P.Z15_PLUNGER[0], (tip, P.DS_THREAD_TIP_Y + 1)).common(
            Part.makeSphere(r, App.Vector(x, tip + r, P.DS_Z)))
        metal.append(L.fuse_all([L.cyl("y", (x, P.DS_Z), P.Z15_THREAD[0], (P.DS_THREAD_TIP_Y, base)), plunger,
                                 hexagon("y", (x, P.DS_Z), af, (plate - nut, plate)),
                                 hexagon("y", (x, P.DS_Z), af, (plate + P.T, plate + P.T + nut))]))
        metal += [L.cyl("y", (x, bz0 + f * ln), 7.0, (P.DS_BODY_Y1, P.DS_BODY_Y1 + P.Z15_TERM)) for f in (0.14, 0.5, 0.86)]
    out.append(L.part("door_switch_metal", "door_switch", compound(metal), "zinc_steel", "bought"))
    out.append(L.part("door_switch_screws", "door_switch", compound(screws), "zinc_steel", "bought",
                      note="The screws in the oven side go into M4 rivet nuts"))

    # Door stops on the body front.
    (y0, y1), (bore, deep) = P.DOOR_STOP_Y, P.DOOR_STOP_BORE
    out.append(L.part("door_stops", "door_switch", compound([
        L.cut_all(L.cyl("y", c, P.DOOR_STOP_D, (y0, y1)), [L.cyl("y", c, bore, (y0 - 1, y0 + deep)), L.cyl("y", c, 4.3, (y0, y1 + 1))])
        for c in P.DOOR_STOPS]), "stainless_rod", "bought", note="They stop the door before the plungers run out of travel"))
    d, ln = P.M4_RIVNUT
    out.append(L.part("door_stop_screws", "door_switch", compound([L.fuse_all([
        bolt("y", c, 4.0, M4_HEAD, y0 + deep, y1 + ln - 1.0), L.cyl("y", c, d, (y1, y1 + ln))]) for c in P.DOOR_STOPS]),
        "stainless_rod", "bought", note="M4, into rivet nuts in the body front. The heads sit below the stop faces"))

    # Wire sleeves, from inside the switch cover to the bay. The low-voltage one starts in the outer half of the cover.
    y, x = P.DOOR_LEAD_Y, P.DOOR_LEAD_X
    zm, zl = P.DOOR_LEAD_Z["door_lead_mains"], P.DOOR_LEAD_Z["door_lead_lv"]
    cy, cz = P.DOOR_LV_CROSSING
    ym, yl = P.DOOR_LEAD_DOWN_Y["door_lead_mains"], P.DOOR_LEAD_DOWN_Y["door_lead_lv"]
    routes = {"door_lead_mains": [(P.DS_X[0], y, zm), (x, y, zm), (x, ym, zm), (x, ym, 56.0), (P.DOOR_LEAD_MAINS_X, ym, 56.0)],
              "door_lead_lv": [(P.DS_X[1], y, zl), (x, y, zl), (x, yl, zl), (x, yl, cz), (x, cy, cz), (P.PANEL_DIVIDER_X - 32.0, cy, cz)]}
    for name, pts in routes.items():
        out.append(L.part(name, "door_switch", L.tube_path(pts, P.DOOR_LEAD_D, 8.0), "cable_black", "bought",
                          note="Heat-rated sleeve. It ends at a plug in the bay" + (". Low-voltage wires on the mains side, in a second sleeve rated 600 V and 200 C. It crosses behind the emergency stop" if "lv" in name else "")))
    return out


def build():
    return electronics() + chamber() + door_switches()
