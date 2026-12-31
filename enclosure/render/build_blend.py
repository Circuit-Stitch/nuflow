"""Build nuflow.blend from meshes/scene.json and the STL files beside it.

    blender -b --factory-startup --python-exit-code 1 --python render/build_blend.py

render_purah.sh runs this on purah. The scene uses meters. The STL files and params.py use mm.

Objects:
    NUFLOW   empty. The parent of every part. It puts the oven feet on the floor.
    DOOR     empty on the hinge axis. The parent of the parts that turn with the door.
    parts    one object for each part in scene.json, in assembled position. The "part"
             property holds its name. "explode" holds its offset for the exploded view.
    cut__*   copies of some parts, sectioned at CUT_X for the cutaway view.
Each camera holds the settings of its view. render.py applies them.
"""
import json
import math
import pathlib
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
sys.dont_write_bytecode = True
import params as P  # noqa: E402
import vfd  # noqa: E402

MM = 0.001
SCENE = json.loads((ROOT / "meshes" / "scene.json").read_text())
PARTS = {p["name"]: p for p in SCENE["parts"]}
SMOOTH_ANGLE = math.radians(30)
EDGE_R = 0.35                   # rounding of every edge, done in the shader, mm
CUT_X = 0.0                     # section plane of the cutaway view. The +X half goes away

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------------------------------------------------------------- helpers

def linear(color):
    """'#RRGGBB' to linear RGB."""
    values = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]


def collection(name):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


def group(names):
    return [p["name"] for p in SCENE["parts"] if p["group"] in names]


# ---------------------------------------------------------------- materials

def principled(name, color, metallic=0.0, rough=0.5, **inputs):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color[:3], 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = rough
    for key, value in inputs.items():
        shader.inputs[key.replace("_", " ")].default_value = value
    return mat


class Nodes:
    """Short calls that add shader nodes to one material."""

    def __init__(self, mat):
        self.tree = mat.node_tree
        self.shader = self.tree.nodes["Principled BSDF"]

    def add(self, kind, inputs=(), **settings):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in settings.items():
            setattr(node, key, value)
        for key, value in dict(inputs).items():
            self.set(node.inputs[key], value)
        return node

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, op, *values):
        return self.add("Math", dict(enumerate(values)), operation=op).outputs[0]

    def vector(self, op, a, b):
        node = self.add("VectorMath", {0: a, 1: b}, operation=op)
        return node.outputs["Value" if op in ("DOT_PRODUCT", "DISTANCE") else "Vector"]

    def combine(self, x, y, z):
        return self.add("CombineXYZ", {"X": x, "Y": y, "Z": z}).outputs[0]

    def rounded(self):
        """A normal that rounds the edges."""
        return self.add("Bevel", {"Radius": EDGE_R * MM}, samples=6).outputs[0]


def round_edges(mat, height=None, strength=0.0, distance=0.0):
    """Round the edges of a material. height is an optional bump."""
    n = Nodes(mat)
    normal = n.rounded()
    if height is not None:
        normal = n.add("Bump", {"Height": height, "Strength": strength, "Distance": distance,
                                "Normal": normal}).outputs[0]
    n.set(n.shader.inputs["Normal"], normal)
    return mat


def brushed(name, color, rough, anisotropy=0.75, grain=1.0):
    """Metal with fine grain. The grain runs along X, or along Y on the faces that point sideways.

    Highlights spread across the grain. They show as upright streaks on the front.
    """
    mat = principled(name, color, 1.0, rough, Anisotropic=anisotropy)
    n = Nodes(mat)
    x, y, z = n.add("SeparateXYZ", {0: n.add("TexCoord").outputs["Object"]}).outputs
    normal = n.add("NewGeometry").outputs["Normal"]
    side = n.math("GREATER_THAN", n.math("ABSOLUTE", n.add("SeparateXYZ", {0: normal}).outputs["X"]), 0.7)
    front = n.math("SUBTRACT", 1.0, side)
    along = n.math("ADD", n.math("MULTIPLY", x, front), n.math("MULTIPLY", y, side))
    up = n.math("GREATER_THAN", n.math("ABSOLUTE", n.add("SeparateXYZ", {0: normal}).outputs["Z"]), 0.5)
    across = n.math("MULTIPLY", y, n.math("MULTIPLY", up, front))      # only faces that point up or down need it

    def lines(length, width, detail):
        at = n.combine(n.math("MULTIPLY", along, 1 / (length * MM)), n.math("MULTIPLY", across, 1 / (width * MM)),
                       n.math("MULTIPLY", z, 1 / (width * MM)))
        return n.add("TexNoise", {"Vector": at, "Scale": 1.0, "Detail": detail}).outputs["Fac"]

    fine, broad = lines(80, 0.35, 5), lines(160, 2.5, 2)
    height = n.math("ADD", fine, n.math("MULTIPLY", broad, 0.4))
    n.set(n.shader.inputs["Roughness"], n.add("MapRange", {
        "Value": fine, "From Min": 0.3, "From Max": 0.7, "To Min": rough - 0.08, "To Max": rough + 0.1}).outputs[0])
    tone = n.add("MapRange", {"Value": height, "From Min": 0.45, "From Max": 0.95,
                              "To Min": 1 - 0.22 * grain, "To Max": 1.0}).outputs[0]
    n.set(n.shader.inputs["Base Color"], n.vector("MULTIPLY", tuple(color[:3]), n.combine(tone, tone, tone)))
    n.set(n.shader.inputs["Tangent"], n.vector("NORMALIZE", n.vector(
        "CROSS_PRODUCT", normal, n.combine(front, side, 0.0)), (0, 0, 0)))
    return round_edges(mat, fine, 0.05 * grain, 0.00002)


def spun(name, color, rough, center):
    """Metal turned on a lathe, with its axis along Y through center (x, z) in mm."""
    mat = principled(name, color, 1.0, rough, Anisotropic=0.85)
    n = Nodes(mat)
    out = n.vector("MULTIPLY", n.vector("SUBTRACT", n.add("TexCoord").outputs["Object"],
                                        (center[0] * MM, 0, center[1] * MM)), (1, 0, 1))
    radius = n.vector("DISTANCE", out, (0, 0, 0))
    rings = n.add("TexNoise", {"W": n.math("MULTIPLY", radius, 6000), "Detail": 3}, noise_dimensions="1D")
    n.set(n.shader.inputs["Tangent"], n.vector("NORMALIZE", out, (0, 0, 0)))
    return round_edges(mat, rings.outputs["Fac"], 0.08, 0.00002)


def powder(name, color, rough):
    """Powder coat, with a fine orange peel texture."""
    mat = principled(name, color, 0, rough, Coat_Weight=0.15, Coat_Roughness=0.25)
    n = Nodes(mat)
    peel = n.add("TexNoise", {"Vector": n.add("TexCoord").outputs["Object"], "Scale": 1100, "Detail": 2})
    return round_edges(mat, peel.outputs["Fac"], 0.12, 0.00006)


def clear(name, tint, ior, smoke=0.0):
    """Flat clear sheet. Light passes straight through. The surface reflects by its angle."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    see = tree.nodes.new("ShaderNodeBsdfTransparent")
    see.inputs["Color"].default_value = (*[c * (1 - smoke) for c in tint], 1)
    gloss = tree.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Roughness"].default_value = 0.0
    fresnel = tree.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(fresnel.outputs[0], mix.inputs["Fac"])
    tree.links.new(see.outputs[0], mix.inputs[1])
    tree.links.new(gloss.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    return mat


def button(name, color):
    """Colored button cap with a fine molded grid."""
    mat = principled(name, color, 0, 0.3, Coat_Weight=0.4, Coat_Roughness=0.1,
                     Emission_Color=(*color, 1), Emission_Strength=0.35)
    n = Nodes(mat)
    x, _, z = n.add("SeparateXYZ", {0: n.add("TexCoord").outputs["Object"]}).outputs
    waves = [n.math("SINE", n.math("MULTIPLY", v, math.tau / (0.8 * MM))) for v in (x, z)]
    return round_edges(mat, n.math("MULTIPLY", *waves), 0.25, 0.0001)


def make_materials():
    c = {look: linear(color) for look, color in P.COLORS.items()}
    warm_steel = (0.47, 0.445, 0.415)
    cap = PARTS["knob_cap"]["box"]
    mats = {
        "stainless_brushed": brushed("Stainless_Brushed", warm_steel, 0.27, 0.85),
        "stainless_2b": brushed("Stainless_2B", (0.60, 0.58, 0.55), 0.33, 0.4, 0.5),
        "stainless_bright": round_edges(principled("Stainless_Bright", (0.66, 0.63, 0.59), 1.0, 0.2)),
        "chamber_metal": brushed("Chamber_Metal", (0.42, 0.39, 0.35), 0.30, 0.8, 0.7),
        "zinc": round_edges(principled("Zinc", (0.52, 0.53, 0.54), 1.0, 0.34)),
        "aluminum": round_edges(principled("Aluminum", (0.66, 0.66, 0.66), 1.0, 0.36)),
        "element_sheath": round_edges(principled("Element_Sheath", c["element_sheath"], 0.7, 0.5)),
        "cream_powder": powder("Cream_Powder", c["cream_powder"], 0.42),
        "black_powder": powder("Black_Powder", (0.018, 0.018, 0.019), 0.42),
        "yellow_enamel": round_edges(principled("Yellow_Enamel", c["yellow_enamel"], 0, 0.28, Coat_Weight=0.5)),
        "ceramic_fiber": principled("Ceramic_Fiber", c["ceramic_fiber"], 0, 0.95),
        "glass_clear": clear("Door_Glass", (0.97, 0.985, 0.98), 1.25),
        # The display glass and lens have a weak reflection so that the text stays readable.
        "glass_vfd": clear("VFD_Glass", (0.97, 0.98, 0.98), 1.12),
        "lens_smoke": clear("Lens_Smoke", (0.82, 0.85, 0.85), 1.16),
        "rubber_black": round_edges(principled("Rubber", (0.012, 0.012, 0.012), 0, 0.6)),
        "silicone_black": round_edges(principled("Silicone", (0.010, 0.010, 0.010), 0, 0.42)),
        "plastic_black": round_edges(principled("Plastic_Black", (0.016, 0.016, 0.017), 0, 0.38)),
        "plastic_red": round_edges(principled("Plastic_Red", (0.50, 0.018, 0.014), 0, 0.34, Coat_Weight=0.2)),
        "plastic_yellow": round_edges(principled("Plastic_Yellow", c["plastic_yellow"], 0, 0.36)),
        "plastic_white": round_edges(principled("Plastic_White", c["plastic_white"], 0, 0.45)),
        "pcb_green": round_edges(principled("PCB_Green", (0.012, 0.11, 0.04), 0, 0.35, Coat_Weight=0.6)),
        "cable_black": principled("Cable", (0.014, 0.014, 0.015), 0, 0.55),
        "fiberglass": principled("Fiberglass", c["fiberglass"], 0, 0.85),
        "plastic_green": button("Cap_Green", (0.004, 0.22, 0.05)),
        "knob_cap": spun("Knob_Cap", (0.70, 0.69, 0.67), 0.24,
                         ((cap[0][0] + cap[1][0]) / 2, (cap[0][2] + cap[1][2]) / 2)),
        "socket_dark": principled("Socket_Dark", (0.02, 0.02, 0.02), 0, 0.6),
        "stop_cap": button("Cap_Red", (0.50, 0.012, 0.010)),
    }
    for ink in ("ink_black", "ink_red", "ink_orange", "ink_yellow"):
        mats[ink] = principled(ink.title(), c[ink], 0, 0.5)
    missing = {p["look"] for p in SCENE["parts"]} - set(mats)
    if missing:
        raise ValueError(f"no material for {missing}")
    return mats


# ---------------------------------------------------------------- parts

def finish(data):
    """Join the STL triangles and smooth every edge below SMOOTH_ANGLE."""
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(data)
    bm.free()
    data.shade_smooth()
    data.set_sharp_from_angle(angle=SMOOTH_ANGLE)


def keep_front_flat(data):
    """Give the panel's front face one flat normal, so its bends do not shade the face beside them."""
    front = {f.index for f in data.polygons if f.normal.y < -0.9999}
    users = {}
    for f in data.polygons:
        for key in f.edge_keys:
            users.setdefault(key, []).append(f.index in front)
    for e in data.edges:
        if len(set(users[e.key])) == 2:
            e.use_edge_sharp = True


def load_stl(path):
    bpy.ops.wm.stl_import(filepath=str(path), global_scale=1.0)
    obj = bpy.context.object
    data = obj.data
    bpy.data.objects.remove(obj)
    data.transform(Matrix.Scale(MM, 4))
    data.materials.clear()
    return data


def load_asset(path, matrix):
    """Import a vendor model and return one mesh in device coordinates.

    matrix is in mm and applies to the model as Blender imports it.
    """
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(path), global_scale=1.0)
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    place = Matrix.Scale(MM, 4) @ Matrix(matrix)
    bm, mats = bmesh.new(), []
    for o in (o for o in new if o.type == "MESH"):
        data = o.data.copy()
        data.transform(place @ o.matrix_world)
        if (place @ o.matrix_world).determinant() < 0:
            data.flip_normals()
        slots = []
        for m in data.materials:
            if m not in mats:
                mats.append(m)
            slots.append(mats.index(m))
        for poly in data.polygons:
            poly.material_index = slots[poly.material_index] if slots else 0
        bm.from_mesh(data)
    out = bpy.data.meshes.new(path.stem)
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    for o in new:
        bpy.data.objects.remove(o)
    return out


# Colors of the parts on each circuit board, in place of one green. A face belongs to the parts when
# its center is above the board's top face. Each region is an axis, a lower limit and an upper limit in
# mm from the low corner of the whole board, and a look. The first region that holds the face wins.
BOARD_LOOKS = {
    "tc_reader": [("Y", 34.5, 99, "plastic_yellow"), ("Y", -1, 34.5, "plastic_black")],
    "usb_isolator": [("Y", -1, 14.5, "zinc"), ("Y", 45, 99, "zinc"), ("Y", 14.5, 45, "plastic_black")],
    "control_board": [("Y", 54.4, 101, "plastic_black"), ("Y", -1, 54.4, "plastic_black")],
    "watchdog_board": [("Y", -1, 18, "plastic_white"), ("Y", 18, 99, "plastic_black")],
    "boost_converter": [("X", -1, 13, "aluminum"), ("X", 13, 32, "plastic_black"), ("X", 32, 99, "aluminum")],
    "level_shifter": [("X", -1, 99, "plastic_black")],
    "sample_board": [("Y", 7, 17, "plastic_white"), ("Y", 25, 28, "zinc"), ("Y", 57, 60, "zinc"), ("Y", 28, 99, "plastic_black")],
}


def color_board(data, name, mats):
    """Give the parts above a flat circuit board their own materials. The board itself stays green."""
    low = [min(v.co[i] for v in data.vertices) / MM for i in range(3)]
    # The board's top is the upward height with the largest area.
    area = {}
    for f in data.polygons:
        if f.normal.z > 0.99:
            z = round(f.center.z / MM, 1)
            area[z] = area.get(z, 0) + f.area
    top = max(area, key=area.get)
    slots = {}
    for f in data.polygons:
        at = [f.center[i] / MM - low[i] for i in range(3)]
        if f.center.z / MM < top + 0.12:
            continue
        for axis, a, b, look in BOARD_LOOKS[name]:
            if a <= at["XYZ".index(axis)] < b:
                if look not in slots:
                    data.materials.append(mats[look])
                    slots[look] = len(data.materials) - 1
                f.material_index = slots[look]
                break


def darken_sockets(data, mat):
    """Give the hex sockets of the panel screws a dark material.

    Seen straight on, the flat bottom of a socket reflects the same light as the head around it.
    """
    data.materials.append(mat)
    for f in data.polygons:
        x, y, z = (v / MM for v in f.center)
        off = min(math.hypot(x - sx, z - sz) for sx, sz in P.PANEL_SCREWS)
        if off < 1.3 and 0.1 < y < 2.5:
            f.material_index = 1


def section(data):
    """A copy of a mesh without its +X half. Flat caps close the cut."""
    bm = bmesh.new()
    bm.from_mesh(data)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7,
                                 plane_co=(CUT_X * MM, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, normal=(1, 0, 0))
    out = data.copy()
    bm.to_mesh(out)
    bm.free()
    out.shade_smooth()
    out.set_sharp_from_angle(angle=SMOOTH_ANGLE)
    return out


# Offsets of the exploded view, mm.
EXPLODE = {
    "bay_divider": (0, 0, 45), "heat_shield": (0, 0, 200),
    "shield_leg_1": (-45, 0, 75), "shield_leg_2": (-45, 0, 75), "shield_leg_3": (45, 0, 75), "shield_leg_4": (45, 0, 75),
    "bay_ledge_left": (-70, 0, 235), "bay_ledge_right": (70, 0, 235), "bay_ledge_front": (0, -40, 235),
    "exhaust_grille": (110, 0, 20), "rear_adapter_mains": (60, 130, 30), "rear_adapter_lv": (-320, -50, 10),
    "front_panel": (0, -190, 15), "panel_mount_left": (-50, -100, 15), "panel_mount_right": (50, -100, 15),
    "vfd_slide_plate": (0, -100, 15),
    "crossbar_front": (0, -40, 210), "crossbar_rear": (0, -40, 210),
    "board_rail_left": (-20, -40, 250), "board_rail_right": (20, -40, 250),
    "board_stop_1": (-20, -40, 287), "board_stop_2": (-20, -40, 287),
    "board_stop_3": (20, -40, 287), "board_stop_4": (20, -40, 287),
    "baffle": (0, 150, 265), "baffle_shield": (0, 50, 265),
    "door_striker": (40, -60, 185), "door_switch_bracket": (60, 0, 185),
    "door_switch_barrier": (110, 20, 185), "door_switch_cover": (180, 40, 185),
    "door_plate": (0, -190, 60),
}
# Parts that the cutaway view shows whole. Every other part that crosses CUT_X is sectioned.
WHOLE = {"heating_element", "fan_wheel", "fan_motor", "sample_board", "high_limit_bulb"}
FOLLOW = {"door_plate_text": "door_plate"} | {n: "front_panel" for n in group({"artwork"})}


def build_parts(mats):
    device = bpy.data.objects.new("NUFLOW", None)
    device["ground"] = -SCENE["ground_z"] * MM
    device.location.z = device["ground"]
    scene.collection.objects.link(device)
    hinge = Vector(SCENE["door"]["point"]) * MM
    door = bpy.data.objects.new("DOOR", None)
    door.parent, door.location = device, hinge
    scene.collection.objects.link(door)
    colls = {}

    def add(name, data, coll, turns=False, cut=None):
        obj = bpy.data.objects.new(("cut__" if cut == "section" else "") + name, data)
        obj.parent = door if turns else device
        if turns:
            obj.matrix_parent_inverse = Matrix.Translation(-hinge)
        obj["part"] = name
        obj["explode"] = EXPLODE.get(FOLLOW.get(name, name), (0, 0, 0))
        if cut:
            obj["cut"] = cut
        if coll not in colls:
            colls[coll] = collection(coll)
        colls[coll].objects.link(obj)
        # Large faces keep a flat normal where they meet a rounded corner.
        flat = obj.modifiers.new("Flat faces", "WEIGHTED_NORMAL")
        flat.keep_sharp, flat.weight = True, 100
        return obj

    for p in SCENE["parts"]:
        name = p["name"]
        if "drawn_in" in p:                     # the mesh of another part already holds it
            continue
        if "asset" in p:
            data = load_asset(ROOT / p["asset"], p["matrix"])
        else:
            data = load_stl(ROOT / "meshes" / p["mesh"])
        data.materials.clear()
        data.materials.append(mats.get(name) or mats[p["look"]])
        finish(data)
        if name == "front_panel":
            keep_front_flat(data)
        if name == "panel_screws":
            darken_sockets(data, mats["socket_dark"])
        if name in BOARD_LOOKS:
            color_board(data, name, mats)
        data.name = name
        crosses = p["box"][1][0] > CUT_X and name not in WHOLE
        add(name, data, p["group"], p["moves_with_door"], "whole" if crosses else None)
        if crosses and p["box"][0][0] < CUT_X:
            add(name, section(data), "section", p["moves_with_door"], "section")
    display = SCENE["display"]
    for obj in vfd.build(display, HERE / "textures", principled, MM):
        o = add(obj.name + "_", obj.data, "display", cut="whole")
        bpy.data.objects.remove(obj)
        o.name = o["part"] = o.name.rstrip("_")
        add(o.name, section(o.data), "section", cut="section")
    check_bounds()


def check_bounds():
    """Compare each object with its box in scene.json."""
    bpy.context.view_layer.update()
    for p in (p for p in SCENE["parts"] if "drawn_in" not in p):
        pts = [Vector(v.co) / MM for v in bpy.data.objects[p["name"]].data.vertices]
        # The vendor boards carry details that the STL files leave out.
        limit = 25.0 if "asset" in p else 0.2
        for axis in range(3):
            low, high = min(q[axis] for q in pts), max(q[axis] for q in pts)
            if abs(low - p["box"][0][axis]) > limit or abs(high - p["box"][1][axis]) > limit:
                raise ValueError(f"{p['name']} axis {axis}: {low:.2f} to {high:.2f}, expected {p['box']}")


# ---------------------------------------------------------------- airflow arrows

def arrow(name, points, color, mats, coll):
    """A smooth arrow through points (y, z) in mm, just ahead of the section plane."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = "3D", 1.5 * MM, 6, 24
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for b, (y, z) in zip(spline.bezier_points, points):
        b.co = ((CUT_X + 4) * MM, y * MM, z * MM)
        b.handle_left_type = b.handle_right_type = "AUTO"
    curve.materials.append(mats[color])
    obj = bpy.data.objects.new(name, curve)
    end, before = Vector((0, *points[-1])), Vector((0, *points[-2]))
    head = bmesh.new()
    bmesh.ops.create_cone(head, cap_ends=True, segments=32, radius1=4.5 * MM, radius2=0, depth=11 * MM)
    data = bpy.data.meshes.new(name + "_head")
    way = (end - before).normalized()
    tip = Matrix.Translation(Vector(((CUT_X + 4), *points[-1])) * MM + way * 4 * MM)
    head.transform(tip @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    head.to_mesh(data)
    head.free()
    data.materials.append(mats[color])
    for o in (obj, bpy.data.objects.new(name + "_head", data)):
        o.parent = bpy.data.objects["NUFLOW"]
        o["extra"] = "airflow"
        coll.objects.link(o)


def build_airflow():
    """Air path of the baffle. Blue air returns to the fan. Orange air leaves it."""
    mats = {"cool": principled("Air_Return", (0.02, 0.25, 0.8), 0, 0.5, Emission_Color=(0.02, 0.3, 1, 1),
                               Emission_Strength=0.8),
            "hot": principled("Air_Heated", (0.9, 0.18, 0.01), 0, 0.5, Emission_Color=(1, 0.2, 0.01, 1),
                              Emission_Strength=0.8)}
    coll = collection("airflow")
    zc, wall = P.CHAMBER_ZC, P.CHAMBER_Y1
    plate, shield = P.BAFFLE_Y0, P.BAFFLE_SHIELD_Y0
    edge, reach = P.BAFFLE_SHIELD[1] / 2, P.BAFFLE_H / 2
    behind, gap = P.BAFFLE_Y1 + P.BAFFLE_GAP / 2, (P.CHAMBER_H / 2 + reach) / 2
    for side, s in (("top", 1), ("bottom", -1)):
        between = (shield + plate) / 2
        arrow(f"air_return_{side}", [(shield - 55, zc + s * (edge - 22)), (shield - 14, zc + s * (edge + 3)),
                                     (between + 2, zc + s * (edge - 8)), (between + 4, zc + s * 42),
                                     (wall - 18, zc + s * 18), (wall + 2, zc + s * 14)], "cool", mats, coll)
        # From the wheel, between the turns of the element, and back out through the outer rings of the grille.
        turns = sum(P.ELEMENT_YS) / len(P.ELEMENT_YS)
        ring = P.ELEMENT_D / 2
        arrow(f"air_heated_{side}", [(turns, zc + s * (P.FAN_WHEEL_D / 2 + 3)), (turns - 0.5, zc + s * (ring - 2)),
                                     (min(P.ELEMENT_YS) - 8, zc + s * (ring - 4)), (wall, zc + s * (P.FAN_GRILLE_D / 2 - 5)), (behind, zc + s * (reach - 14)),
                                     (plate + 2, zc + s * gap), (plate - 40, zc + s * (gap - 3)),
                                     (plate - 120, zc + s * (gap - 14))], "hot", mats, coll)


# ---------------------------------------------------------------- studio

WARM, WARM_SOFT, COOL = (1.0, 0.72, 0.46), (1.0, 0.92, 0.84), (0.72, 0.90, 0.95)
# Studio lights: location and target in m, width, height, power in W, color.
LIGHTS = {
    "Key_Top": ((-0.25, -0.9, 1.65), (0, 0.1, 0.15), 1.5, 0.7, 15, WARM_SOFT),
    # Tall strips behind the camera. The brushed front stretches them into upright streaks.
    "Strip_L": ((-0.62, -2.6, 0.65), (-0.1, 0, 0.25), 0.12, 1.7, 10, WARM_SOFT),
    "Strip_C": ((0.12, -3.0, 0.8), (0.05, 0, 0.25), 0.07, 1.5, 4, WARM_SOFT),
    "Strip_R": ((0.78, -2.6, 0.65), (0.1, 0, 0.25), 0.12, 1.7, 7, WARM_SOFT),
    "Side_L": ((-1.8, 0.0, 0.7), (0, 0.2, 0.2), 0.5, 1.4, 22, WARM_SOFT),
    "Side_R": ((1.8, 0.1, 0.7), (0, 0.2, 0.2), 0.5, 1.4, 22, WARM_SOFT),
    "Rim_Back": ((0.3, 1.5, 1.4), (0, 0.4, 0.3), 1.6, 0.25, 12, WARM_SOFT),
    # Dim panels to each side. The curved ends of the handle reflect them.
    "Wing_L": ((-1.5, -1.9, 0.7), (0, 0, 0.25), 0.7, 1.2, 5, WARM_SOFT),
    "Wing_R": ((1.5, -1.9, 0.7), (0, 0, 0.25), 0.7, 1.2, 5, WARM_SOFT),
    # The Front_Fill light shows only on matte surfaces, so it does not wash out the metal.
    "Front_Fill": ((0, -2.4, 0.9), (0, 0, 0.1), 1.6, 1.0, 34, WARM_SOFT),
    "Backdrop_Wash": ((0, 0.9, 2.2), (0, 2.4, 0.8), 2.6, 0.8, 42, COOL),
}
# Lights that only some views use, in the same form.
EXTRA_LIGHTS = {
    "Top_Soft": ((-1.0, 0.3, 1.9), (0, 0.2, 0), 1.2, 1.2, 24, WARM_SOFT),
    # Large panels that the front and the right side reflect in the angled views.
    "Quarter_Front": ((-1.7, -2.4, 0.9), (0, 0, 0.15), 1.1, 1.7, 17, WARM_SOFT),
    "Quarter_Side": ((1.15, 1.75, 0.52), (0.24, 0.2, 0.2), 1.1, 1.15, 13, WARM_SOFT),
    "Wire_Light": ((-0.1, -0.7, 0.85), (-0.03, 0, 0.05), 1.6, 0.10, 9, WARM_SOFT),
    # Beside the section plane of the cutaway, aimed into the electronics bay.
    "Bay_Light": ((0.55, 0.15, 0.10), (-0.05, 0.24, 0.05), 0.40, 0.08, 7, WARM_SOFT),
    "Cut_Fill": ((1.9, -0.7, 0.8), (0, 0.2, 0.25), 1.1, 1.1, 24, WARM_SOFT),
}
# Glossy surfaces do not reflect these lights.
MATTE_ONLY = {"Front_Fill", "Backdrop_Wash"}
QUARTER = ["Quarter_Front", "Quarter_Side"]
# These lights reflect in the display window. The display close-up turns them off.
STRIPS = ["Strip_L", "Strip_C", "Strip_R"]


def area_light(name, loc, target, width, height, power, color, coll):
    light = bpy.data.lights.new(name, "AREA")
    light.shape, light.size, light.size_y = "RECTANGLE", width, height
    light.energy, light.color = power, color
    obj = bpy.data.objects.new(name, light)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = False
    coll.objects.link(obj)
    return obj


def build_studio():
    coll = collection("studio")
    # The floor curves up into the back wall.
    bm = bmesh.new()
    start, radius = 1.6, 0.9
    profile = [(-6.0, 0.0)]
    for i in range(33):
        a = math.radians(-90 + 90 * i / 32)
        profile.append((start + radius * math.cos(a), radius + radius * math.sin(a)))
    profile.append((start + radius, 9.0))
    left, right = ([bm.verts.new((x, y, z)) for y, z in profile] for x in (-14, 14))
    for i in range(len(profile) - 1):
        bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
    data = bpy.data.meshes.new("Backdrop")
    bm.to_mesh(data)
    bm.free()
    data.shade_smooth()
    floor = principled("Backdrop", (0.016, 0.032, 0.034), 0, 0.16, Specular_IOR_Level=0.6)
    data.materials.append(floor)
    backdrop = bpy.data.objects.new("Backdrop", data)
    coll.objects.link(backdrop)
    # The side, rim and extra lights skip the backdrop, so the glossy floor shows no bright patches.
    skip = bpy.data.collections.new("skip_backdrop")
    skip.objects.link(backdrop)
    skip.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for name, spec in LIGHTS.items():
        light = area_light(name, *spec, coll)
        light["light"] = name
        if name in ("Side_L", "Side_R", "Rim_Back"):
            light.light_linking.receiver_collection = skip
    for name, spec in EXTRA_LIGHTS.items():
        light = area_light(name, *spec, coll)
        light["extra"], light.light_linking.receiver_collection = name, skip
    for name in MATTE_ONLY:
        bpy.data.objects[name].visible_glossy = False
    # Warm light inside the chamber, along its front edges. The camera does not see the lamps.
    y0, z0, z1 = P.CHAMBER_Y0, P.CHAMBER_Z0, P.CHAMBER_Z1
    device = bpy.data.objects["NUFLOW"]
    for name, loc, target, size, power in (
            ("Glow_Top", (0, y0 + 22, z1 - 6), (0, y0 + 190, z0 + 50), (300, 14), 0.30),
            ("Glow_L", (-P.CHAMBER_XR + 8, y0 + 14, P.CHAMBER_ZC), (60, y0 + 230, P.CHAMBER_ZC), (12, 170), 0.17),
            ("Glow_R", (P.CHAMBER_XR - 8, y0 + 14, P.CHAMBER_ZC), (-60, y0 + 230, P.CHAMBER_ZC), (12, 170), 0.17)):
        area_light(name, [v * MM for v in loc], [v * MM for v in target], size[0] * MM, size[1] * MM,
                   power, WARM, coll).parent = device
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value = (0.20, 0.34, 0.36, 1)
    back.inputs["Strength"].default_value = 0.16
    scene.world = world


# ---------------------------------------------------------------- views

# The view of the electronics bay hides these. It keeps the oven floor and feet that carry the tray.
ABOVE_BAY = [n for n in group({"body", "chamber", "door", "door_switch"}) if n not in ("oven_floor", "oven_feet", "oven_foot_bolts")] \
    + ["heat_shield", "heat_shield_screws", "shield_notch_trim", "shield_front_trim", "bay_seals", "bay_ledge_left", "bay_ledge_right",
       "bay_ledge_front", "ledge_rivets", "ledge_grommets", "exhaust_grille", "grille_rivets", "door_lead_grommets"]
SHEETS = [p["name"] for p in SCENE["parts"] if p["kind"] == "sheet_metal"]


def view(name, eye, target, width, size, lens_shift=None, exposure=0.0, dof=None, **settings):
    """Add a camera. eye and target are in mm. width is the frame width at the target, in mm.

    lens_shift aims a level camera with a shifted lens. Upright edges then stay upright.
    """
    ground = -SCENE["ground_z"]
    eye, target = (Vector(v) + Vector((0, 0, ground)) for v in (eye, target))
    data = bpy.data.cameras.new(name)
    data.sensor_fit, data.sensor_width = "HORIZONTAL", 36
    cam = bpy.data.objects.new(name, data)
    way = target - eye
    if lens_shift:
        data.shift_y = way.z / width
        way.z = 0
    cam.location = eye * MM
    cam.rotation_euler = way.to_track_quat("-Z", "Y").to_euler()
    data.lens = 36 * way.length / width
    data.clip_start, data.clip_end = 0.01, 50
    if dof:
        data.dof.use_dof, data.dof.focus_distance, data.dof.aperture_fstop = True, way.length * MM, dof
    settings = dict(dict(show=[], hide=[], dark=[], turn=0, door=0, lift=0, explode=False, cut=False, extra=[]), **settings)
    cam["view"] = json.dumps(dict(settings, size=size, exposure=exposure))
    bpy.data.collections["cameras"].objects.link(cam)
    scene.camera = scene.camera or cam


def orbit(target, azimuth, elevation, distance):
    """A point around target. Azimuth 0 is the front, 90 is the right side."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return [target[0] + distance * math.cos(e) * math.sin(a), target[1] - distance * math.cos(e) * math.cos(a),
            target[2] + distance * math.sin(e)]


def build_views():
    collection("cameras")
    mid = (P.DOOR_Z1 + SCENE["ground_z"]) / 2
    panel_z, vx, vz = P.PANEL_ZC, SCENE["display"]["x"], SCENE["display"]["z"]
    view("front", (0, -2800, panel_z + 40), (0, 0, mid - 1), 615, (2000, 1420), lens_shift=True, dark=["Strip_C"])
    t = (20, 200, mid - 2)
    view("three_quarter", orbit(t, 33, 17, 2300), t, 800, (2000, 1460), extra=QUARTER)
    view("closeup_panel", (0, -2400, panel_z), (0, 0, panel_z + 21), 500, (2400, 620), lens_shift=True, dark=["Strip_C"])
    t = (vx + 42, SCENE["display"]["glass_front_y"], vz + 0.5)
    view("closeup_vfd", orbit(t, -14, 9, 420), t, 50, (2000, 900), dof=22.0, dark=STRIPS + ["Front_Fill"], exposure=-0.2, extra=["Wire_Light"])
    t = (0, 40, 200)
    view("door_open", orbit(t, 14, 19, 2300), t, 840, (2000, 1420), door=P.DOOR_OPEN_DEG, extra=QUARTER)
    t = (0, 195, 200)
    view("cutaway", orbit(t, 66, 13, 2100), t, 645, (2000, 1440), cut=True, exposure=0.3,
         extra=["Cut_Fill", "Quarter_Front", "Bay_Light", "airflow"])
    t = (0, 215, 35)
    view("electronics_bay", orbit(t, 30, 43, 2000), t, 700, (2000, 1560), extra=["Top_Soft", "Bay_Light"], dark=["Rim_Back"], exposure=0.1,
         hide=ABOVE_BAY)
    t = (25, 190, 258)
    view("exploded", orbit(t, 32, 20, 3400), t, 1010, (2000, 1840), explode=True, exposure=0.25, lift=20, extra=["Top_Soft"] + QUARTER,
         show=SHEETS + [n for n in FOLLOW if n != "print_estop"])
    t = (0, 240, mid - 2)
    view("rear", orbit(t, 24, 14, 2300), t, 800, (2000, 1480), turn=180, extra=QUARTER)


def main():
    build_parts(make_materials())
    build_airflow()
    build_studio()
    build_views()
    r = scene.render
    r.engine = "CYCLES"
    r.image_settings.file_format = "PNG"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 256
    scene.cycles.adaptive_threshold = 0.01
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 14
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.sample_clamp_indirect = 6
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    vfd.add_bloom(scene, bpy.context.view_layer)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "nuflow.blend"), compress=True)
    print("saved", ROOT / "nuflow.blend", len(bpy.data.objects), "objects")


main()
