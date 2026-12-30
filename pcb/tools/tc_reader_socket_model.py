"""Build the 3D model of the Omega PCC-SMP socket.

Run with FreeCAD's Python. It opens no window:
  /Applications/FreeCAD.app/Contents/Resources/bin/python tc_reader_socket_model.py

Writes PCC-SMP-K.step (solids) and PCC-SMP-K.wrl (the same boxes, with color).
All sizes come from the Omega PCC-SMP drawing, in mm.

Model frame: X points from the plug opening to the pins. Y points up in the top
view, so the minus pin is at +Y. Z = 0 is the top of the board. The origin is
the midpoint between the two signal pins, the same as the footprint.
"""
import os
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tc_reader/lib/3d')

FRONT = -18.3        # plug face: 4.8 to the bracket + 13.5 to the pin row
BODY_L, BODY_W, BODY_H = 16.0, 15.5, 6.3
SLOT_Y = 3.95        # contacts are 7.9 apart
SLOT_Z = 2.2         # slot height. Read from the front view, not dimensioned to the board.
NYLON, METAL, DARK = (0.90, 0.87, 0.74), (0.80, 0.55, 0.38), (0.12, 0.12, 0.12)

# (x0, x1, y0, y1, z0, z1, color)
boxes = [
    # Body, with a solid shell around the two contact slots.
    (FRONT + 1.0, FRONT + BODY_L, -BODY_W / 2, BODY_W / 2, 0, BODY_H, NYLON),
    (FRONT, FRONT + 1.0, -BODY_W / 2, BODY_W / 2, 0, SLOT_Z - 1.2, NYLON),
    (FRONT, FRONT + 1.0, -BODY_W / 2, BODY_W / 2, SLOT_Z + 1.2, BODY_H, NYLON),
    (FRONT, FRONT + 1.0, -1.6, 1.6, SLOT_Z - 1.2, SLOT_Z + 1.2, NYLON),
    (FRONT, FRONT + 1.0, 6.3, BODY_W / 2, SLOT_Z - 1.2, SLOT_Z + 1.2, NYLON),
    (FRONT, FRONT + 1.0, -BODY_W / 2, -6.3, SLOT_Z - 1.2, SLOT_Z + 1.2, NYLON),
    (FRONT + 0.9, FRONT + 1.0, 1.6, 6.3, SLOT_Z - 1.2, SLOT_Z + 1.2, DARK),
    (FRONT + 0.9, FRONT + 1.0, -6.3, -1.6, SLOT_Z - 1.2, SLOT_Z + 1.2, DARK),
    # Mounting bracket: 1.6 wide, legs 15.7 apart, tips 2.8 below the body.
    (-14.3, -12.7, -8.05, 8.05, BODY_H, BODY_H + 0.4, METAL),
    (-14.3, -12.7, 7.65, 8.05, -2.8, BODY_H, METAL),
    (-14.3, -12.7, -8.05, -7.65, -2.8, BODY_H, METAL),
]
for s in (1, -1):    # +1 is the minus terminal, -1 is the plus terminal
    ys = sorted((s * 1.7, s * 7.05))
    leg = sorted((s * 6.65, s * 7.05))
    boxes += [
        (FRONT + BODY_L, -1.2, ys[0], ys[1], 3.9, 4.3, METAL),
        (-1.2, 2.5, ys[0], ys[1], 3.9, 4.3, METAL),
        (-1.2, 2.5, leg[0], leg[1], 0.5, 4.3, METAL),
        (-0.8, 0.8, leg[0], leg[1], -4.3, 0.5, METAL),
    ]


def write_wrl(path):
    """KiCad reads VRML at 0.1 inch per unit."""
    k = 1 / 2.54
    out = ['#VRML V2.0 utf8']
    for x0, x1, y0, y1, z0, z1, c in boxes:
        out.append(
            'Transform { translation %.4f %.4f %.4f children [ Shape { appearance Appearance '
            '{ material Material { diffuseColor %.2f %.2f %.2f } } geometry Box { size %.4f %.4f %.4f } } ] }'
            % ((x0 + x1) / 2 * k, (y0 + y1) / 2 * k, (z0 + z1) / 2 * k, *c,
               (x1 - x0) * k, (y1 - y0) * k, (z1 - z0) * k))
    open(path, 'w').write('\n'.join(out) + '\n')


def write_step(path):
    sys.path.append('/Applications/FreeCAD.app/Contents/Resources/lib')
    import FreeCAD
    import Part
    groups = {}
    for x0, x1, y0, y1, z0, z1, c in boxes:
        if c == DARK:
            continue
        b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, FreeCAD.Vector(x0, y0, z0))
        groups[c] = groups[c].fuse(b) if c in groups else b
    shape = Part.makeCompound([g.removeSplitter() for g in groups.values()])
    shape.exportStep(path)
    print('STEP bounds', shape.BoundBox)


write_wrl(os.path.join(OUT, 'PCC-SMP-K.wrl'))
write_step(os.path.join(OUT, 'PCC-SMP-K.step'))
