"""Build the whole enclosure and write the model files.

    freecadcmd assembly.py

Output, in this folder or in NUFLOW_OUT:
    nuflow.FCStd                   every part as a named object, in groups
    step/nuflow.step               the assembly
    step/<part>.step               each part, in its assembled position
    dxf/<part>.dxf                 flat pattern of each sheet metal part
    meshes/<group>__<part>.stl     each part for Blender, in mm and in position
    meshes/scene.json              materials, groups, hinge and display text for Blender

The door is closed in every file. color_model.py adds colors to nuflow.FCStd.
"""
import contextlib
import glob
import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App  # noqa: E402
import Import  # noqa: E402
import MeshPart  # noqa: E402
import lib as L  # noqa: E402
import params as P  # noqa: E402

GROUPS = {
    "body": "Oven body", "chamber": "Chamber", "door": "Door", "bay": "Electronics bay", "electronics": "Electronics",
    "panel": "Front panel", "display": "Display", "controls": "Controls", "estop": "Emergency stop",
    "artwork": "Printed artwork", "door_switch": "Door switches",
}
# These parts become one surface when the panel is filled, sanded and coated. The renderer draws them as one mesh.
FINISHED = {"front_panel": ("panel_relief_fill", "panel_stud_heads")}
MESH_DEFLECTION, MESH_ANGLE = 0.05, 0.15        # mm and radians


@contextlib.contextmanager
def quiet():
    """Hide the STEP writer's log. It writes to the process output, not to sys.stdout."""
    sys.stdout.flush()
    keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    try:
        yield
    finally:
        os.dup2(keep, 1)
        os.close(keep)
        os.close(null)


def folder(name, pattern):
    """Return an output folder with its old generated files removed."""
    path = os.path.join(P.OUT, name)
    os.makedirs(path, exist_ok=True)
    for old in glob.glob(os.path.join(path, pattern)):
        os.remove(old)
    return path


def write_document(parts):
    doc = App.newDocument("nuflow")
    groups = {}
    for key, label in GROUPS.items():
        groups[key] = doc.addObject("App::DocumentObjectGroup", "group_" + key)
        groups[key].Label = label
    objects = {}
    for p in parts:
        o = doc.addObject("Part::Feature", p["name"])
        o.Label = p["name"]
        o.Shape = p["shape"]
        for key, value, text in (("Material", p["material"], P.MATERIALS[p["material"]]["label"]),
                                 ("Kind", p["kind"], "sheet_metal, bought, oven or print"),
                                 ("Note", p.get("note", ""), "Remark"),
                                 ("MovesWithDoor", "yes" if "pose" in p else "no", "Turns about the door hinge")):
            o.addProperty("App::PropertyString", key, "Nuflow", text)
            setattr(o, key, value)
        groups[p["group"]].addObject(o)
        objects[p["name"]] = o
    doc.recompute()
    doc.saveAs(os.path.join(P.OUT, "nuflow.FCStd"))
    return objects


def main():
    failed = [name for name, ok, _ in P.checks() if not ok]
    if failed:
        print(f"WARNING: layout checks failed: {failed}")
    parts = L.collect()
    unknown = {p["group"] for p in parts} - set(GROUPS)
    if unknown:
        raise ValueError(f"unknown groups {unknown}")
    objects = write_document(parts)

    step, dxf, meshes = folder("step", "*.step"), folder("dxf", "*.dxf"), folder("meshes", "*.stl")
    with quiet():
        Import.export([objects[p["name"]] for p in parts if p["kind"] != "print"], os.path.join(step, "nuflow.step"))
        for p in parts:
            if p["kind"] != "print":
                Import.export([objects[p["name"]]], os.path.join(step, p["name"] + ".step"))

    rows, shapes = [], {p["name"]: p["shape"] for p in parts}
    drawn_in = {n: k for k, names in FINISHED.items() for n in names}
    for p in parts:
        name, look = p["name"], P.MATERIALS[p["material"]]["look"]
        file = f"{p['group']}__{name}.stl"
        shape = L.fuse_all([p["shape"]] + [shapes[n] for n in FINISHED[name]]) if name in FINISHED else p["shape"]
        MeshPart.meshFromShape(Shape=shape, LinearDeflection=MESH_DEFLECTION, AngularDeflection=MESH_ANGLE).write(
            os.path.join(meshes, file))
        b = p["shape"].optimalBoundingBox()
        row = dict(name=name, mesh=file, group=p["group"], kind=p["kind"], material=p["material"], look=look,
                   color=P.COLORS[look], moves_with_door="pose" in p, note=p.get("note", ""),
                   box=[[round(v, 3) for v in q] for q in ((b.XMin, b.YMin, b.ZMin), (b.XMax, b.YMax, b.ZMax))])
        if name in drawn_in:
            row["drawn_in"] = drawn_in[name]
        if p["flat"]:
            L.write_dxf(p["flat"], os.path.join(dxf, name + ".dxf"))
            row.update(dxf=f"dxf/{name}.dxf", flat_size=[round(v, 2) for v in p["flat"]["size"]])
        # Blender cannot read STEP files. Their shapes are already in the STL files.
        if p.get("asset", "").endswith(".stl"):
            row.update(asset=p["asset"], matrix=p["matrix"])
        rows.append(row)
    scene = dict(
        units="mm", axes="+X right, +Y rear, +Z up. The STL files are in position with the door closed",
        door=dict(L.door_pose(), about="Turn the parts with moves_with_door by a positive angle about axis at point"),
        ground_z=P.GROUND_Z,
        display=dict(rows=P.DISPLAY_TEXT, x=P.VFD_X, z=P.VFD_Z, glass_front_y=P.VFD_TUBE_Y, char=P.VFD_CHAR,
                     char_pitch=P.VFD_CHAR_PITCH, row_pitch=P.VFD_ROW_PITCH, color=P.COLORS["vfd_glow"]),
        matrix_note="matrix places the asset in mm. It replaces the STL of the same part",
        parts=rows)
    with open(os.path.join(meshes, "scene.json"), "w") as f:
        json.dump(scene, f, indent=1)
    sheets = sum(p["kind"] == "sheet_metal" for p in parts)
    print(f"assembly: {len(parts)} parts, {sheets} flat patterns, written to {P.OUT}")
    return 1 if failed else 0


try:
    code = main()
except Exception:
    traceback.print_exc(file=sys.stdout)
    code = 2
sys.stdout.flush()
os._exit(code)
