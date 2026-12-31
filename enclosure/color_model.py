"""Color the objects in nuflow.FCStd by material.

FreeCAD stores colors only when its interface code is loaded. make.sh runs this
script on purah with Qt's offscreen platform, so no window opens.

    FREECAD_QT_QPA_PLATFORM=offscreen freecadcmd color_model.py

Set NUFLOW_OUT to the folder that holds nuflow.FCStd.
"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P  # noqa: E402


def main():
    if os.environ.get("FREECAD_QT_QPA_PLATFORM") != "offscreen":
        raise SystemExit("Set FREECAD_QT_QPA_PLATFORM=offscreen. Without it, this script opens a window")
    import FreeCAD as App
    import FreeCADGui as Gui
    Gui.showMainWindow()
    doc = App.openDocument(os.path.join(P.OUT, "nuflow.FCStd"))
    n = 0
    for o in doc.Objects:
        if not hasattr(o, "Material") or not hasattr(o, "Kind"):
            continue
        look = P.MATERIALS[o.Material]["look"]
        o.ViewObject.ShapeColor = tuple(int(P.COLORS[look][i:i + 2], 16) / 255 for i in (1, 3, 5))
        o.ViewObject.Transparency = P.TRANSPARENT.get(look, 0)
        n += 1
    doc.save()
    print(f"colored {n} objects")


try:
    main()
    code = 0
except BaseException:
    traceback.print_exc(file=sys.stdout)
    code = 1
sys.stdout.flush()
os._exit(code)
