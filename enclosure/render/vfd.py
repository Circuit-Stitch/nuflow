"""Vacuum fluorescent display for the Nuflow render.

The recipe comes from DOAT, enclosure/concept_art/3D/scripts/build_scene.py. The tube holds,
from back to front:
    A black plate with the phosphor dots. Lit dots glow. Unlit dots show as dim gray.
    A fine hexagonal grid mesh, with one framed window for each character.
    Heater filaments. These are plain thin wires. They do not glow, as the bench test showed.
draw_images() writes the textures. build() makes the objects. add_bloom() sets up the compositor.
The character sizes come from ../meshes/scene.json. Lengths are in mm.
"""
import math

import bmesh
import bpy
import numpy as np

COLS = 40
DOTS_X, DOTS_Y = 5, 8           # the eighth dot row is the underline
PX_PER_MM = 60
HEX_PITCH, HEX_WIRE = 0.14, 0.022
MARGIN = 1.0                    # plate around the characters
ANODE_DEPTH = 2.5               # front of the glass to the phosphor
GRID_AHEAD, WIRE_AHEAD = 0.5, 1.3
WIRES, WIRE_D = 6, 0.03
GLOW = (0.28, 1.0, 0.85)
EMISSION = 2.0
BLOOM = {"Type": "Bloom", "Quality": "Medium", "Threshold": 0.0, "Smoothness": 0.1,
         "Strength": 0.41, "Saturation": 1.0}

# 5 x 7 font, ASCII 0x20 to 0x5A. Five column bytes for each character, bit 0 at the top.
_FONT = """
0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000
001C224100 0041221C00 082A1C2A08 08083E0808 0050300000 0808080808 0060600000 2010080402
3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503
3649494936 064949291E 0036360000 0056360000 0008142241 1414141414 4122140800 0201510906
324979413E 7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090101 3E41415132
7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F0204027F 7F0408107F 3E4141413E
7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 7F2018207F
6314081463 0304780403 6151494543
""".split()
FONT = {chr(0x20 + n): bytes.fromhex(h) for n, h in enumerate(_FONT)}


def box_blur(a, r):
    """Box blur of radius r pixels along both image axes."""
    for axis in (0, 1):
        pad = [(r + 1, r) if k == axis else (0, 0) for k in range(a.ndim)]
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
        hi = np.take(c, np.arange(2 * r + 1, c.shape[axis]), axis=axis)
        lo = np.take(c, np.arange(0, c.shape[axis] - 2 * r - 1), axis=axis)
        a = (hi - lo) / (2 * r + 1)
    return a


def hex_distance(x, y, pitch):
    """Distance from each point to the nearest hexagon center, measured across the flats."""
    s = pitch / math.sqrt(3)
    q, r = (math.sqrt(3) / 3 * x - y / 3) / s, (2 / 3 * y) / s
    p = -q - r
    rq, rp, rr = np.round(q), np.round(p), np.round(r)
    dq, dp, dr = abs(rq - q), abs(rp - p), abs(rr - r)
    fix_q = (dq > dp) & (dq > dr)
    fix_r = ~fix_q & (dr >= dp)
    rq = np.where(fix_q, -rp - rr, rq)
    rr = np.where(fix_r, -rq - rp, rr)
    vx, vy = x - s * math.sqrt(3) * (rq + rr / 2), y - s * 1.5 * rr
    d = np.zeros_like(x)
    for a in (0, 60, 120):
        d = np.maximum(d, np.abs(vx * math.cos(math.radians(a)) + vy * math.sin(math.radians(a))))
    return d


def draw_images(display, folder):
    """Write the three textures. Return the images and the size of the area they cover."""
    rows = display["rows"]
    if len(rows) != 2 or any(len(r) != COLS or set(r) - set(FONT) for r in rows):
        raise ValueError(f"the display needs two rows of {COLS} characters from the font: {rows}")
    char_w, char_h = display["char"]
    pitch, row_pitch = display["char_pitch"], display["row_pitch"]
    dx, dy = char_w / DOTS_X, char_h / (DOTS_Y - 1)     # char_h covers seven dot rows
    cell_h = dy * DOTS_Y
    area_w, area_h = COLS * pitch + 2 * MARGIN, 2 * row_pitch + 2 * MARGIN
    w, h = int(area_w * PX_PER_MM), int(area_h * PX_PER_MM)
    lit, phosphor, mesh_a, mesh_c = (np.zeros((h, w), np.float32) for _ in range(4))

    def px(mm):
        return int(round(mm * PX_PER_MM))

    dot_w, dot_h = dx * 0.80, dy * 0.76
    dw, dh, corner = px(dot_w), px(dot_h), 0.10 * PX_PER_MM
    yy, xx = np.mgrid[0:dh, 0:dw] + 0.5
    qx = np.maximum(np.abs(xx - dw / 2) - (dw / 2 - corner), 0)
    qy = np.maximum(np.abs(yy - dh / 2) - (dh / 2 - corner), 0)
    dot = np.clip(corner + 0.5 - np.hypot(qx, qy), 0, 1).astype(np.float32)
    windows = []
    for row, text in enumerate(rows):
        for col, ch in enumerate(text):
            x0 = MARGIN + col * pitch + (pitch - char_w) / 2
            top = area_h - MARGIN - row * row_pitch - (row_pitch - cell_h) / 2
            windows.append((x0, top - cell_h, row))
            for i in range(DOTS_X):
                for j in range(DOTS_Y):
                    c0, r0 = px(x0 + i * dx + (dx - dot_w) / 2), px(top - j * dy - (dy + dot_h) / 2)
                    at = np.s_[r0:r0 + dh, c0:c0 + dw]
                    phosphor[at] = np.maximum(phosphor[at], dot)
                    if j < 7 and FONT[ch][i] >> j & 1:
                        lit[at] = np.maximum(lit[at], dot)
    ys, xs = (np.mgrid[0:h, 0:w] + 0.5) / PX_PER_MM
    wire = hex_distance(xs, ys, HEX_PITCH) > HEX_PITCH / 2 - HEX_WIRE / 2
    pad, frame = 0.26, 0.22
    for x0, y0, _ in windows:
        x1, y1 = x0 + char_w + pad, y0 + cell_h + pad
        at = np.s_[px(y0 - pad - frame):px(y1 + frame), px(x0 - pad - frame):px(x1 + frame)]
        mesh_a[at], mesh_c[at] = 1.0, 0.16
    for x0, y0, row in windows:
        x1, y1 = x0 + char_w + pad, y0 + cell_h + pad
        at = np.s_[px(y0 - pad):px(y1), px(x0 - pad):px(x1)]
        mesh_a[at], mesh_c[at] = wire[at], 0.12
        ty = y1 + frame + 0.05 if row == 0 else y0 - pad - frame - 0.55
        at = np.s_[max(px(ty), 0):px(ty + 0.5), px(x0 + char_w / 2 - 0.6):px(x0 + char_w / 2 + 0.6)]
        mesh_a[at], mesh_c[at] = 1.0, 0.45
    # Light scatters in the glass, so a blurred copy of the lit dots adds a halo.
    halo = 0.35 * box_blur(box_blur(lit, px(0.18)), px(0.18))
    glow = np.clip(lit + halo + 0.025 * phosphor, 0, 1)
    plate, gray = np.array((0.006, 0.007, 0.007)), np.array((0.22, 0.25, 0.24))
    one = np.ones((h, w))
    arrays = {
        "vfd_lit": np.dstack([glow[..., None] * np.array(GLOW), one]),
        "vfd_plate": np.dstack([plate + phosphor[..., None] * (gray - plate), one]),
        "vfd_mesh": np.dstack([mesh_c, mesh_c, mesh_c, mesh_a]),
    }
    folder.mkdir(exist_ok=True)
    images = []
    for name, arr in arrays.items():
        img = bpy.data.images.new(name + "_draw", w, h, alpha=name == "vfd_mesh")
        img.pixels.foreach_set(arr.astype(np.float32).ravel())
        img.filepath_raw = str(folder / f"{name}.png")
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
        img = bpy.data.images.load(str(folder / f"{name}.png"))
        img.name = name
        img.pack()
        img.filepath_raw = f"//render/textures/{name}.png"      # no local path in the .blend
        images.append(img)
    return images, (area_w, area_h)


def _textured_plane(name, size, center, y, mat, mm):
    """A plane that faces the front of the oven."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    corners = ((0, 0), (1, 0), (1, 1), (0, 1))
    face = bm.faces.new([bm.verts.new(((center[0] + (u - 0.5) * size[0]) * mm, y * mm,
                                       (center[1] + (v - 0.5) * size[1]) * mm)) for u, v in corners])
    for loop, c in zip(face.loops, corners):
        loop[uv].uv = c
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat)
    return bpy.data.objects.new(name, data)


def build(display, folder, principled, mm):
    """Return the display objects, in device coordinates. principled() makes a material."""
    (lit, plate, mesh), area = draw_images(display, folder)
    center, front = (display["x"], display["z"]), display["glass_front_y"]

    anode = principled("VFD_Anode", (0, 0, 0), 0, 0.8, Specular_IOR_Level=0.05, Emission_Strength=EMISSION)
    nodes, links = anode.node_tree.nodes, anode.node_tree.links
    shader = nodes["Principled BSDF"]
    for img, socket, interpolation in ((lit, "Emission Color", "Cubic"), (plate, "Base Color", "Linear")):
        tex = nodes.new("ShaderNodeTexImage")
        tex.image, tex.interpolation = img, interpolation
        links.new(tex.outputs["Color"], shader.inputs[socket])

    grid = principled("VFD_Grid", (0.1, 0.1, 0.1), 0, 0.7, Specular_IOR_Level=0.1)
    nodes, links = grid.node_tree.nodes, grid.node_tree.links
    tex = nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = mesh, "Closest"
    links.new(tex.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    links.new(tex.outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])

    y = front + ANODE_DEPTH
    objects = [_textured_plane("vfd_anode", area, center, y, anode, mm),
               _textured_plane("vfd_grid", area, center, y - GRID_AHEAD, grid, mm),
               _textured_plane("vfd_back", (area[0] + 18, area[1] + 9), center, y + 0.3,
                               principled("VFD_Back", (0.004, 0.005, 0.005), 0, 0.8, Specular_IOR_Level=0.05), mm)]
    bm = bmesh.new()
    length = area[0] + 10
    for k in range(WIRES):
        z = center[1] - area[1] / 2 + 0.9 + k * (area[1] - 1.8) / (WIRES - 1)
        ends = []
        for x in (center[0] - length / 2, center[0] + length / 2):
            ends.append([bm.verts.new((x * mm, (y - WIRE_AHEAD + WIRE_D / 2 * math.cos(a)) * mm,
                                       (z + WIRE_D / 2 * math.sin(a)) * mm))
                         for a in (math.tau * i / 8 for i in range(8))])
        for i in range(8):
            bm.faces.new((ends[0][i], ends[1][i], ends[1][(i + 1) % 8], ends[0][(i + 1) % 8]))
    data = bpy.data.meshes.new("vfd_filaments")
    bm.to_mesh(data)
    bm.free()
    data.materials.append(principled("VFD_Filament", (0.80, 0.77, 0.72), 1.0, 0.30))
    objects.append(bpy.data.objects.new("vfd_filaments", data))
    return objects


def add_bloom(scene, view_layer):
    """Bloom the display light alone. The anode has its own light group."""
    view_layer.lightgroups.add(name="VFD")
    bpy.data.objects["vfd_anode"].lightgroup = "VFD"
    tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = tree
    layers, glare = tree.nodes.new("CompositorNodeRLayers"), tree.nodes.new("CompositorNodeGlare")
    for key, value in BLOOM.items():
        glare.inputs[key].default_value = value
    add = tree.nodes.new("ShaderNodeMix")
    add.data_type, add.blend_type = "RGBA", "ADD"
    add.inputs["Factor"].default_value = 1.0
    out = tree.nodes.new("NodeGroupOutput")
    sock = {s.identifier: s for s in add.inputs}
    tree.links.new(layers.outputs["Combined_VFD"], glare.inputs["Image"])
    tree.links.new(layers.outputs["Image"], sock["A_Color"])
    tree.links.new(glare.outputs["Glare"], sock["B_Color"])
    tree.links.new(next(s for s in add.outputs if s.identifier == "Result_Color"), out.inputs[0])
