"""Render the cameras of nuflow.blend into renders/.

    blender -b --factory-startup --python-exit-code 1 nuflow.blend --python render/render.py -- [--preview] [view ...]

Each camera is one view. With no view names, every camera renders.
--preview renders at half size with fewer samples, into renders/preview/.

build_blend.py stores the settings of a view in the camera's "view" property:
    size      width and height in pixels
    show      part names to show. When it is empty, every part shows
    hide      part names to hide
    dark      names of the studio lights to turn off
    turn      angle of the whole device about the vertical, in degrees
    door      door angle in degrees
    lift      height added to the whole device, in mm
    explode   true to move each part by its "explode" offset
    cut       true to swap in the sectioned copies
    exposure  exposure change in stops
    extra     names of the lights and arrows that only this view shows
"""
import json
import math
import pathlib
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parent.parent
MM = 0.001
TURN_Y = 0.224                  # the device turns about its middle, in m


def use_gpus():
    """Turn on every OptiX GPU, or every CUDA GPU when OptiX finds none. Stop when there is no GPU."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        prefs.compute_device_type = kind
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            print("devices:", kind, [d.name for d in gpus], flush=True)
            return
    raise SystemExit("no OptiX or CUDA GPU. Run this on purah with render_purah.sh")


def pose(view):
    """Set the part positions and visibility for one view."""
    device, door = bpy.data.objects["NUFLOW"], bpy.data.objects["DOOR"]
    pivot = Vector((0, TURN_Y, 0))
    turn = Matrix.Rotation(math.radians(view["turn"]), 4, "Z")
    device.rotation_euler.z = math.radians(view["turn"])
    device.location = pivot - turn @ pivot + Vector((0, 0, device["ground"] + view["lift"] * MM))
    door.rotation_euler.x = math.radians(view["door"])
    for obj in bpy.data.objects:
        if "extra" in obj:
            obj.hide_render = obj["extra"] not in view["extra"]
        elif "light" in obj:
            obj.hide_render = obj["light"] in view["dark"]
        elif "part" in obj:
            part = obj["part"]
            hidden = part in view["hide"] or (view["show"] and part not in view["show"])
            if "cut" in obj:                    # "whole" when a sectioned copy replaces it, or "section"
                hidden = hidden or (obj["cut"] == "section") != view["cut"]
            obj.hide_render = bool(hidden)
            obj.location = [v * MM for v in obj["explode"]] if view["explode"] else (0, 0, 0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    preview = "--preview" in args
    cameras = {o.name: o for o in bpy.data.objects if o.type == "CAMERA"}
    names = [a for a in args if not a.startswith("--")] or list(cameras)
    if set(names) - set(cameras):
        raise SystemExit(f"unknown views {set(names) - set(cameras)}. The views are {list(cameras)}")
    use_gpus()
    scene = bpy.context.scene
    scene.cycles.device = "GPU"
    for name in dir(scene.render):              # no file path, date or host name in the PNG files
        if name.startswith("use_stamp_"):
            setattr(scene.render, name, False)
    out = ROOT / "renders" / ("preview" if preview else "")
    out.mkdir(parents=True, exist_ok=True)
    if preview:
        scene.render.resolution_percentage = 50
        scene.cycles.samples = 64
    for name in names:
        view = json.loads(cameras[name]["view"])
        pose(view)
        scene.camera = cameras[name]
        scene.render.resolution_x, scene.render.resolution_y = view["size"]
        scene.view_settings.exposure = view["exposure"]
        scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("wrote", scene.render.filepath, flush=True)


main()
