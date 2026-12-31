"""Shared dimensions and part positions for the Nuflow enclosure.

Plain Python. This file does not import FreeCAD, so Blender can read it too.

Units are mm. X=0 is the oven centerline, Y=0 is the front face of the control
strip, and Z=0 is the bottom of the oven's own feet. +X is right as seen from
the front, +Y points to the rear, and +Z points up.

Every input that came from a source has a tag:
    PUBLISHED  printed by the oven's maker
    DRAWING    scaled from the CO-14 drawing, within about 3 mm
    GUESS      no source, or a photo estimate
    DATASHEET  from a part's drawing, data sheet, board file or CAD file
    DESIGN     chosen for this project

Put real measurements in measured.json, beside this file, as {"BODY_W": 476.2}.
They replace the values here, and every derived value follows.
Set NUFLOW_MEASURED to read another file. Set NUFLOW_OUT to write the generated
files to another folder.

Commands:
    python3 params.py            Run the layout checks.
    python3 params.py --measure  List the oven values to measure.
    python3 params.py --parts    List the bought part values to measure.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("NUFLOW_OUT", HERE)      # generated files go here

PUBLISHED, DRAWING, GUESS = "PUBLISHED", "DRAWING", "GUESS"
DATASHEET, DESIGN = "DATASHEET", "DESIGN"

_path = os.environ.get("NUFLOW_MEASURED", os.path.join(HERE, "measured.json"))
MEASURED = json.load(open(_path)) if os.path.exists(_path) else {}
REGISTRY = {}   # name -> dict(kind, value, tag, note)


def _reg(kind, name, value, tag, note):
    if name in REGISTRY:
        raise ValueError(f"{name} is registered twice")
    value = MEASURED.get(name, value)
    REGISTRY[name] = dict(kind=kind, value=value, note=note,
                          tag="MEASURED" if name in MEASURED else tag)
    return value


def oven(name, value, tag, note=""):
    return _reg("oven", name, value, tag, note)


def bought(name, value, tag, note=""):
    return _reg("bought", name, value, tag, note)


# ================================================================ materials
# r_in is the inside bend radius. k is the K-factor for the flat pattern.
# look is the appearance name for the renderer.
_IN = 25.4
MATERIALS = {
    "crs_16ga": dict(
        label='16 ga A1008 cold-rolled steel, 0.060"', t=0.060 * _IN, r_in=0.052 * _IN, k=0.40,
        density=7.85e-6, source="OSH Cut radius. SendCutSend K-factor.", look="black_powder"),
    "crs_16ga_cream": dict(
        label='16 ga A1008 steel, 0.060", cream powder coat', t=0.060 * _IN, r_in=0.052 * _IN,
        k=0.40, density=7.85e-6, source="Same as crs_16ga.", look="cream_powder"),
    "ss304_16ga": dict(
        label='16 ga 304 stainless, 0.060"', t=0.060 * _IN, r_in=0.060 * _IN, k=0.44,
        density=8.0e-6, source="GUESS. Get the radius and K-factor from the shop.",
        look="stainless_2b"),
    "ss304_20ga": dict(
        label='20 ga 304 stainless, 0.036"', t=0.036 * _IN, r_in=0.036 * _IN, k=0.44,
        density=8.0e-6, source="GUESS. Get the radius and K-factor from the shop.",
        look="stainless_2b"),
    "ss304_20ga_yellow": dict(
        label='20 ga 304 stainless, 0.036", safety yellow baked enamel', t=0.036 * _IN, r_in=0.036 * _IN, k=0.44,
        density=8.0e-6, source="Used flat only.", look="yellow_enamel"),
    # Not sheet metal parts to order. These name the look and the density.
    "stainless_brushed": dict(label="Oven outer skin", density=8.0e-6, look="stainless_brushed"),
    "aluminized": dict(label="Oven chamber lining", density=7.85e-6, look="chamber_metal"),
    "stainless_rod": dict(label="Stainless wire, rod and screws", density=8.0e-6,
                          look="stainless_bright"),
    "zinc_steel": dict(label="Plated hardware, outside the chamber only", density=7.85e-6,
                       look="zinc"),
    "aluminum": dict(label="Aluminum", density=2.7e-6, look="aluminum"),
    "insulation": dict(label="Ceramic fiber blanket", density=0.13e-6, look="ceramic_fiber"),
    "glass_clear": dict(label="Oven door glass", density=2.5e-6, look="glass_clear"),
    "glass_vfd": dict(label="Display tube glass", density=2.5e-6, look="glass_vfd"),
    "lens_smoke": dict(label="2 mm smoked polycarbonate", density=1.2e-6, look="lens_smoke"),
    "rubber_black": dict(label="Rubber", density=1.2e-6, look="rubber_black"),
    "silicone_black": dict(label="Door gasket and window border", density=1.2e-6,
                           look="silicone_black"),
    "plastic_black": dict(label="Molded plastic", density=1.3e-6, look="plastic_black"),
    "plastic_red": dict(label="Emergency stop head and STOP cap", density=1.3e-6,
                        look="plastic_red"),
    "plastic_green": dict(label="START cap", density=1.3e-6, look="plastic_green"),
    "plastic_yellow": dict(label="Emergency stop ring", density=1.3e-6, look="plastic_yellow"),
    "plastic_white": dict(label="Relay and terminal plastic", density=1.3e-6,
                          look="plastic_white"),
    "pcb_green": dict(label="Circuit board, FR-4", density=1.85e-6, look="pcb_green"),
    "element_sheath": dict(label="Heater sheath", density=7.8e-6, look="element_sheath"),
    "cable_black": dict(label="Cable and conduit", density=1.3e-6, look="cable_black"),
    "fiberglass": dict(label="Thermocouple braid", density=1.5e-6, look="fiberglass"),
    "ink_black": dict(label="Printed ink", density=1e-6, look="ink_black"),
    "ink_red": dict(label="Printed ink", density=1e-6, look="ink_red"),
    "ink_orange": dict(label="Printed ink", density=1e-6, look="ink_orange"),
    "ink_yellow": dict(label="Printed ink", density=1e-6, look="ink_yellow"),
}
# Approximate sRGB colors. The renderer may refine them.
COLORS = {
    "cream_powder": "#E9E0C8", "black_powder": "#17181A", "ink_black": "#141414",
    "ink_red": "#B3372B", "ink_orange": "#E2662A", "ink_yellow": "#DDA12B",
    "plastic_red": "#C02A22", "plastic_green": "#138A3E", "plastic_yellow": "#F2B705",
    "vfd_glow": "#5CF2D6", "yellow_enamel": "#F5C400",
    "stainless_brushed": "#C9CBCC", "stainless_2b": "#B9BCBE", "stainless_bright": "#D2D4D6",
    "chamber_metal": "#A9ABA9", "zinc": "#B4B8BC", "aluminum": "#C4C7CA", "element_sheath": "#5B4A42",
    "ceramic_fiber": "#EFEBE0", "glass_clear": "#CFE3E6", "glass_vfd": "#2C4246", "lens_smoke": "#3A3D3F",
    "rubber_black": "#1C1C1D", "silicone_black": "#1A1A1B", "plastic_black": "#202123",
    "plastic_white": "#E6E5DF", "pcb_green": "#1E5B3A", "cable_black": "#19191A", "fiberglass": "#D8D2BE",
}
TRANSPARENT = {"glass_clear": 75, "glass_vfd": 40, "lens_smoke": 45}      # percent
T = MATERIALS["crs_16ga"]["t"]              # steel thickness
R_IN = MATERIALS["crs_16ga"]["r_in"]
SETBACK = T + R_IN                          # outside face to bend tangent line
SS_T = MATERIALS["ss304_16ga"]["t"]
SHIELD_T = MATERIALS["ss304_20ga"]["t"]

# Shop limits. The source is DOAT/enclosure/sheet_metal/MANUFACTURING.md.
CUTOUT_TO_BEND = 10.0        # cutout edge to the outside of a bend
PEM_TO_BEND = 11.3           # PEM center to the bend tangent line
PEM_TO_EDGE = 9.7            # M4 PEM center to a sheet edge
M3_PEM_TO_EDGE = 4.8         # the same for M3. The nut maker's limit for S-M3-1. Ask the shop for its own limit
MIN_FLANGE = 0.309 * _IN     # outside length after bending

# ================================================================ hardware
M3_CLEAR, M4_CLEAR, M5_CLEAR = 3.4, 4.5, 5.5
M3_PEM, M4_PEM = 4.22, 5.41
M4_HEAD_D, M4_HEAD_H = 8.0, 2.4
M4_RIVNUT = (6.0, 10.0)                     # body diameter, which is also the hole, and length
M3_RIVNUT = (5.0, 9.0)

# ================================================================ oven: outside
BODY_W = oven("BODY_W", 475.0, PUBLISHED, "Outer width")
BODY_H = oven("BODY_H", 351.0, PUBLISHED, "Body height without the feet")
FOOT_H = oven("FOOT_H", 24.0, PUBLISHED, "Foot height")
OVEN_D = oven("OVEN_D", 449.0, PUBLISHED, "Rear panel to door face")
FOOT_PITCH_X = oven("FOOT_PITCH_X", 398.0, PUBLISHED, "Foot centers, across")
FOOT_PITCH_Y = oven("FOOT_PITCH_Y", 389.0, PUBLISHED, "Foot centers, front to rear")
FOOT_FRONT_Y = oven("FOOT_FRONT_Y", 31.0, DRAWING, "Front foot center behind the strip face")
FOOT_D = oven("FOOT_D", 21.0, DRAWING, "Foot diameter at the top. It tapers to 85%")
SKIN_T = oven("SKIN_T", 0.8, GUESS, "Outer skin thickness")

BODY_Z0 = FOOT_H
BODY_Z1 = BODY_Z0 + BODY_H
OVEN_FEET = [(sx * FOOT_PITCH_X / 2, y) for y in (FOOT_FRONT_Y, FOOT_FRONT_Y + FOOT_PITCH_Y)
             for sx in (-1, 1)]

# ---- strip, lip and body front
STRIP_H = oven("STRIP_H", 54.0, DRAWING, "Control strip height")
LIP_H = oven("LIP_H", 15.0, DRAWING, "Fixed lip between the strip and the door")
STRIP_PROJ = oven("STRIP_PROJ", 43.0, DRAWING, "Strip box projection ahead of the body front")
STRIP_Z0 = BODY_Z0
STRIP_Z1 = STRIP_Z0 + STRIP_H
LIP_Z0, LIP_Z1 = STRIP_Z1, STRIP_Z1 + LIP_H
BODY_FRONT_Y = STRIP_PROJ
BODY_REAR_Y = OVEN_D

# ---- door
DOOR_H = oven("DOOR_H", 282.0, DRAWING, "Door height")
DOOR_T = oven("DOOR_T", 27.0, DRAWING, "Door thickness, scaled from the top view")
DOOR_GAP = oven("DOOR_GAP", 0.5, GUESS, "Gap around the closed door")
DOOR_W = BODY_W
DOOR_Z0 = LIP_Z1
DOOR_Z1 = DOOR_Z0 + DOOR_H
HINGE_Y = oven("HINGE_Y", 1.0, GUESS, "Hinge axis behind the door face, at the visible hinge plates")
HINGE_UP = oven("HINGE_UP", 2.5, GUESS, "Hinge axis above the lip")
HINGE_Z = DOOR_Z0 + HINGE_UP
DOOR_OPEN_DEG = oven("DOOR_OPEN_DEG", 90.0, GUESS, "Angle of the fully open door")
WINDOW_W = oven("WINDOW_W", 368.0, DRAWING, "Black window border, outside width")
WINDOW_H = oven("WINDOW_H", 190.0, DRAWING, "Black window border, outside height")
WINDOW_TOP = oven("WINDOW_TOP", 54.0, DRAWING, "Door top to window border top")
WINDOW_R = oven("WINDOW_R", 18.0, GUESS, "Window border corner radius")
GLASS_W = oven("GLASS_W", 347.0, DRAWING, "Clear glass width")
GLASS_H = oven("GLASS_H", 169.0, DRAWING, "Clear glass height")
GLASS_T = oven("GLASS_T", 4.0, GUESS, "Thickness of each pane")
DOOR_BAND_D = oven("DOOR_BAND_D", DOOR_T - 2 * SKIN_T, GUESS,
                   "Free depth behind the door skin, below the window, where the warning plate rivets go")
WINDOW_ZC = DOOR_Z1 - WINDOW_TOP - WINDOW_H / 2
HANDLE_W = oven("HANDLE_W", 454.0, DRAWING, "Handle width")
HANDLE_H = oven("HANDLE_H", 34.0, DRAWING, "Handle height")
HANDLE_PROJ = oven("HANDLE_PROJ", 46.0, DRAWING, "Handle projection ahead of the door face")
HANDLE_TOP = oven("HANDLE_TOP", 14.5, DRAWING, "Door top to handle top")
HANDLE_BAND = oven("HANDLE_BAND", 17.0, DRAWING, "Handle thickness at its center, top view")
HANDLE_ZC = DOOR_Z1 - HANDLE_TOP - HANDLE_H / 2
DOOR_SLOT_N = oven("DOOR_SLOT_N", 24, DRAWING, "Vent slots along the door top")
DOOR_SLOT = oven("DOOR_SLOT", (5.0, 14.0, 15.9), DRAWING, "Door slot width, length and pitch")
DOOR_BOTTOM = DOOR_Z0 + DOOR_GAP
_slots = int((DOOR_Z1 - DOOR_BOTTOM - 24.0 - DOOR_SLOT[0]) / DOOR_SLOT[2]) + 1
DOOR_SIDE_SLOT_Z = [(DOOR_BOTTOM + DOOR_Z1) / 2 + (i - (_slots - 1) / 2) * DOOR_SLOT[2] for i in range(_slots)]

# ---- chamber
CHAMBER_W = oven("CHAMBER_W", 356.0, PUBLISHED, "Interior width")
CHAMBER_D = oven("CHAMBER_D", 292.0, PUBLISHED, "Interior depth")
CHAMBER_H = oven("CHAMBER_H", 216.0, PUBLISHED, "Interior height")
CHAMBER_Z0 = oven("CHAMBER_Z0", WINDOW_ZC - CHAMBER_H / 2, GUESS,
                  "Chamber floor height. Assumes the window is centered on the chamber")
CHAMBER_Y0 = oven("CHAMBER_Y0", BODY_FRONT_Y, GUESS, "Front of the chamber")
CHAMBER_T = oven("CHAMBER_T", 0.8, GUESS, "Chamber wall thickness")
INSUL_T = oven("INSUL_T", 25.0, GUESS, "Insulation thickness")
CHAMBER_Z1 = CHAMBER_Z0 + CHAMBER_H
CHAMBER_ZC = CHAMBER_Z0 + CHAMBER_H / 2
CHAMBER_Y1 = CHAMBER_Y0 + CHAMBER_D
CHAMBER_XR = CHAMBER_W / 2
CAVITY_TOP_Z = CHAMBER_Z0 - CHAMBER_T - INSUL_T     # underside of the chamber insulation

# ---- electronics bay: the space under the chamber, from the control strip to the rear panel
BAY_FLOOR_Z = STRIP_Z0 + SKIN_T
BAY_H = oven("BAY_H", CAVITY_TOP_Z - BAY_FLOOR_Z, GUESS,
             "Free height from the oven floor to the lowest part under the chamber")
BAY_D = oven("BAY_D", 447.0, GUESS,
             "Free depth on the floor, from the strip face to the first obstacle. Assumes that nothing stands behind the chamber below BAY_H")
REAR_LIP_H = oven("REAR_LIP_H", 16.0, GUESS, "Upturned lip at the rear edge of the oven floor")
BAY_TOP_Z = BAY_FLOOR_Z + BAY_H

# ---- racks
RACK_N = oven("RACK_N", 3, PUBLISHED, "Number of racks")
RACK_PITCH = oven("RACK_PITCH", 49.0, PUBLISHED, "Rack spacing")
RACK_WIRE_D = oven("RACK_WIRE_D", 5.0, GUESS, "Rack guide wire diameter")
RACK_GUIDE_IN = oven("RACK_GUIDE_IN", 12.0, GUESS, "Rack guide reach from the side wall")
RACK_Z0 = oven("RACK_Z0", CHAMBER_ZC - RACK_PITCH * (RACK_N - 1) / 2, GUESS,
               "Top of the lowest rack guide")
RACK_Z = [RACK_Z0 + i * RACK_PITCH for i in range(int(RACK_N))]

# ---- fan and element
FAN_X = oven("FAN_X", 0.0, GUESS, "Fan center across the chamber")
FAN_Z = oven("FAN_Z", CHAMBER_ZC, GUESS, "Fan center height")
FAN_GRILLE_D = oven("FAN_GRILLE_D", 150.0, GUESS, "Slotted grille diameter")
FAN_HUB_D = oven("FAN_HUB_D", 60.0, GUESS, "Plain center of the grille")
FAN_WHEEL_D = oven("FAN_WHEEL_D", 130.0, GUESS, "Fan wheel diameter")
FAN_WHEEL_T = oven("FAN_WHEEL_T", 25.0, GUESS, "Fan wheel thickness")
GRILLE_RINGS = oven("GRILLE_RINGS", 4, GUESS, "Rings of slots in the grille, from a photo")
GRILLE_RIBS = oven("GRILLE_RIBS", 12, GUESS, "Ribs that cross the grille's slots")
GRILLE_RIB_W = oven("GRILLE_RIB_W", 3.2, GUESS, "Width of each grille rib")
GRILLE_SLOT = oven("GRILLE_SLOT", (0.15, 0.62), GUESS, "Start and width of each slot, as fractions of the ring spacing")
ELEMENT_D = oven("ELEMENT_D", 180.0, GUESS, "Element ring, centerline diameter")
ELEMENT_WIRE_D = oven("ELEMENT_WIRE_D", 7.0, GUESS, "Element rod diameter")
ELEMENT_TURNS = oven("ELEMENT_TURNS", 2, GUESS, "Element turns, from the spare part photo")
ELEMENT_PITCH = oven("ELEMENT_PITCH", 13.0, GUESS, "Space between turns")
ELEMENT_Y0 = oven("ELEMENT_Y0", CHAMBER_Y1 + 14.0, GUESS, "First turn, behind the grille")
ELEMENT_YS = [ELEMENT_Y0 + i * ELEMENT_PITCH for i in range(int(ELEMENT_TURNS))]
MOTOR_D = oven("MOTOR_D", 70.0, GUESS, "Fan motor diameter")
MOTOR_L = oven("MOTOR_L", 45.0, GUESS, "Fan motor length")

# ---- rear panel
REAR_MOTOR_VENT = oven("REAR_MOTOR_VENT", (112.0, 118.0, 3, 12), GUESS,
                       "Rear motor vent: width, height, columns, rows. From a photo")
REAR_TOP_VENT = oven("REAR_TOP_VENT", (310.0, 32.0, 8, 3), GUESS,
                     "Rear top vent: width, height, columns, rows. From a photo")
REAR_BUMPER = oven("REAR_BUMPER", (31.0, 38.0, 46.0, 163.0), DRAWING,
                   "Rear bumpers: width, height, projection and spacing")

# ================================================================ bought parts
VFD_BOARD = bought("VFD_BOARD", (210.0, 42.0, 1.6), GUESS, "U5A board. Photo estimate, W +/-4, H +/-1.5")
VFD_HOLE_D = bought("VFD_HOLE_D", 3.5, GUESS)
VFD_HOLE_IN = bought("VFD_HOLE_IN", 3.5, GUESS, "Hole center to the board end. One hole at each end")
VFD_HOLE_DOWN = bought("VFD_HOLE_DOWN", 13.0, GUESS, "Hole center below the board top")
VFD_COLS = 40
VFD_SPAN = bought("VFD_SPAN", 159.0, GUESS, "First character's left edge to the last character's right edge")
VFD_CHAR_RATIO = bought("VFD_CHAR_RATIO", 0.65, GUESS, "Character width over pitch. Photo ratio")
VFD_CHAR_H = bought("VFD_CHAR_H", 5.0, GUESS, "Character height")
VFD_ROW_PITCH = bought("VFD_ROW_PITCH", 6.7, GUESS, "Between the two rows")
VFD_LIT_H = bought("VFD_LIT_H", 12.4, GUESS, "Lit height, two rows with underlines")
VFD_CHAR_PITCH = VFD_SPAN / (VFD_COLS - 1 + VFD_CHAR_RATIO)
VFD_CHAR = (VFD_CHAR_RATIO * VFD_CHAR_PITCH, VFD_CHAR_H)
VFD_LIT = (VFD_SPAN, VFD_LIT_H)
VFD_GLASS = bought("VFD_GLASS", (186.0, 27.0), GUESS, "Glass tube, without the nub below it")
VFD_NUB = bought("VFD_NUB", (4.0, 5.0), GUESS, "Glass seal nub at the bottom center: width, length below the glass")
VFD_NUB_Y = bought("VFD_NUB_Y", 4.0, GUESS, "Front of the glass to the nub's center")
VFD_NUB_CLEAR = 1.0                         # least gap around the nub. It is an uneven vacuum seal, so nothing may touch it
VFD_TUBE_T = bought("VFD_TUBE_T", 8.0, GUESS, "Glass tube thickness. Its leads and supports hold it off the board")
VFD_FRONT = bought("VFD_FRONT", 10.4, GUESS, "Tube front ahead of the board's front face")
# The two tall parts behind the board. Heights are from the board's rear face.
# Positions are from the board's left and top edges, seen from the rear.
VFD_T2_H = bought("VFD_T2_H", 16.0, GUESS, "Transformer T2, height")
VFD_T2_AT = bought("VFD_T2_AT", (117.0, 26.5), GUESS, "T2 center. Photo scale, within about 1.5")
VFD_T2_SIZE = bought("VFD_T2_SIZE", (17.0, 17.0, 6.0, 23.0), GUESS, "T2 winding width and height, taped core width and height. Photo scale")
VFD_C19_H = bought("VFD_C19_H", 15.0, GUESS, "Capacitor C19, height")
VFD_C19_AT = bought("VFD_C19_AT", (200.5, 32.0, 10.0), GUESS, "C19 center and diameter. Photo scale, within about 1.5")
VFD_REAR = max(VFD_T2_H, VFD_C19_H)         # tallest part
VFD_CN1 = bought("VFD_CN1", (60.0, 5.0), GUESS, "CN1 center from the left end and above the bottom")
ADAPTER = bought("ADAPTER", (27.33, 28.03, 1.6), DATASHEET, "VFD adapter v4")
ADAPTER_GAP = bought("ADAPTER_GAP", 11.0, GUESS, "Display board to adapter board")
ADAPTER_H = bought("ADAPTER_H", 18.8, DATASHEET, "Adapter with headers, overall")

ENC_BOARD = bought("ENC_BOARD", (25.4, 25.4, 1.57), DATASHEET, "Adafruit 4991 or 5880")
ENC_BODY = bought("ENC_BODY", (12.5, 13.2, 6.5), DATASHEET)
ENC_BUSHING = bought("ENC_BUSHING", (7.0, 5.0), DATASHEET, "Diameter and length")
ENC_SHAFT = bought("ENC_SHAFT", (6.0, 15.0), DATASHEET, "Diameter and length from the body face")
ENC_DEPTH = bought("ENC_DEPTH", 31.0, DATASHEET, "Shaft tip to the last part behind the board")
ENC_HOLE_D = bought("ENC_HOLE_D", 7.2, GUESS)
KNOB = bought("KNOB", (28.0, 16.0), DESIGN, "Diameter and height. No part chosen")
KNOB_GAP = 1.0

BTN_HOLE_D = bought("BTN_HOLE_D", 16.2, GUESS, "16 mm momentary button. No part chosen")
BTN_HEAD = bought("BTN_HEAD", (18.0, 18.0, 9.0), GUESS, "Square head: width, height, projection")
BTN_CAP = bought("BTN_CAP", (13.5, 13.5), GUESS, "Colored cap inside the black head")
BTN_BODY = bought("BTN_BODY", (18.0, 30.0), GUESS, "Diameter over the nut, depth behind the panel face")

ESTOP_HOLE_D = bought("ESTOP_HOLE_D", 22.5, DATASHEET, "Schneider XB4 size. ZB4BS834 is a candidate")
ESTOP_HEAD = bought("ESTOP_HEAD", (30.0, 39.5), GUESS,
                    "Diameter and projection. Schneider ZB4BS834 has a 30 head. The projection is from the 40 head")
ESTOP_BODY = bought("ESTOP_BODY", (30.0, 46.5, 43.0), DATASHEET, "Width, height, depth behind the face")
ESTOP_RING = bought("ESTOP_RING", (48.0, 1.5), DESIGN, "Diameter and thickness. The standard plate is 60")

Z15_BODY = bought("Z15_BODY", (49.2, 17.45, 24.2), DATASHEET, "Omron Z-15GQ-B: length, thickness, depth")
Z15_HOLE_D = bought("Z15_HOLE_D", 4.2, DATASHEET)
Z15_HOLE_PITCH = bought("Z15_HOLE_PITCH", 25.4, DATASHEET)
Z15_HOLE_END = bought("Z15_HOLE_END", 11.9, DATASHEET, "Hole to body end")
Z15_HOLE_BOTTOM = bought("Z15_HOLE_BOTTOM", 9.2, DATASHEET, "Hole centerline to the body bottom")
Z15_THREAD_BASE = bought("Z15_THREAD_BASE", 16.3, DATASHEET, "Hole centerline to the thread base")
Z15_THREAD = bought("Z15_THREAD", (12.0, 13.1), DATASHEET, "Diameter and length")
Z15_COLLAR_D = bought("Z15_COLLAR_D", 16.0, DATASHEET)
Z15_PLUNGER = bought("Z15_PLUNGER", (8.35, 11.9), DATASHEET, "Diameter and tip radius")
Z15_PLUNGER_FAR = bought("Z15_PLUNGER_FAR", 23.3, DATASHEET, "Plunger to the far hole, along the body")
Z15_OP = bought("Z15_OP", 21.8, DATASHEET, "Thread base to the plunger tip at the operating point")
Z15_PT = bought("Z15_PT", 0.4, DATASHEET, "Pretravel, maximum")
Z15_MD = bought("Z15_MD", 0.05, DATASHEET, "Movement differential, maximum")
Z15_OP_TOL = bought("Z15_OP_TOL", 0.8, DATASHEET, "Tolerance of the operating point")
Z15_OT = bought("Z15_OT", 5.5, DATASHEET, "Overtravel, minimum")
Z15_TEMP_MAX = bought("Z15_TEMP_MAX", 80.0, DATASHEET, "Highest ambient temperature, in degrees C")
Z15_TERM = bought("Z15_TERM", 4.0, GUESS, "Terminal screws below the body")
Z15_NUT = bought("Z15_NUT", (15.6, 4.0), DATASHEET, "Across flats, and one hex nut plus one lock nut")
Z15_PANEL_HOLE = 12.5

SSR = bought("SSR", (44.45, 58.89, 34.29), DATASHEET, "Schneider SSP1A125BDT with cover")
SSR_HOLES = bought("SSR_HOLES", (47.6, 4.9), DATASHEET, "Pitch along the length, and diameter")
SSR_RJC = bought("SSR_RJC", 0.8, DATASHEET, "Junction to case, in C/W")
CONTACTOR = bought("CONTACTOR", (68.5, 33.5, 40.8), DATASHEET,
                   "Finder 66.82.8.120.4300: length over the flange, width, depth with its tabs")
CONTACTOR_BODY = bought("CONTACTOR_BODY", (51.5, 31.0, 3.0), DATASHEET, "Body length, body depth, flange thickness")
CONTACTOR_HOLES = bought("CONTACTOR_HOLES", (59.5, 4.5), DATASHEET, "Pitch and diameter. The diameter is a guess")
CONTACTOR_PLUG = bought("CONTACTOR_PLUG", 20.0, GUESS, "Room for insulated tab connectors and their wires")
RELAY = bought("RELAY", (15.5, 79.0, 65.0), DATASHEET, "G2R on a DIN socket: width, length, height. It lies on its side")
BAY_FAN = bought("BAY_FAN", (40.0, 20.0, 32.0, 4.3), DATASHEET, "Noctua NF-A4x20 5V: frame, depth, hole pitch and hole size")
BAY_FAN_FLOW = bought("BAY_FAN_FLOW", 9.4, DATASHEET, "Free air flow of one fan, m3/h")
BAY_FAN_A = bought("BAY_FAN_A", 0.10, DATASHEET, "Highest current of one fan at 5 V, in A")
BAY_FAN_TEMP_MAX = bought("BAY_FAN_TEMP_MAX", 70.0, GUESS, "Highest air temperature, in C. Published for the PWM model only")
DIN_H = 7.5
CONTROL_BOARD = bought("CONTROL_BOARD", (45.0, 100.0, 1.6), GUESS, "GaggiaBoard V3 assumed")
CONTROL_BOARD_H = bought("CONTROL_BOARD_H", (23.1, 2.9), GUESS, "Above the board bottom, and leads below")
TC_READER = bought("TC_READER", (51.0, 74.0, 1.6), DATASHEET)
TC_READER_HOLES = bought("TC_READER_HOLES", (43.5, 66.5, 3.2), DATASHEET, "Pitch and diameter")
TC_READER_H = bought("TC_READER_H", 6.7, DATASHEET, "Socket height above the board")
TC_SOCKET_PITCH = bought("TC_SOCKET_PITCH", 20.0, DATASHEET)
BOOST = bought("BOOST", (45.0, 21.0, 14.0), GUESS, "18 V converter")
SHIFTER = bought("SHIFTER", (15.24, 20.45, 12.0), DATASHEET, "Adafruit 757 with headers")
USB_ISO = bought("USB_ISO", (30.48, 52.0, 10.0), DATASHEET, "Adafruit 2107")
USB_ISO_HOLES = bought("USB_ISO_HOLES", (22.86, 38.1, 2.5), DATASHEET, "Pitch and diameter")
BREAKER = bought("BREAKER", (34.93, 34.93, 16.76), DATASHEET, "TE W58. No part chosen")
BREAKER_HOLE_D = bought("BREAKER_HOLE_D", 11.3, DATASHEET)
USB_JACK = bought("USB_JACK", (10.0, 14.0, 12.0), GUESS, "Panel USB socket on a short cable: width, height, depth. No part chosen")
BREAKER_DEPTH = bought("BREAKER_DEPTH", 28.0, DATASHEET, "Body plus terminals")
FUSE_HOLE_D = bought("FUSE_HOLE_D", 12.7, GUESS)
FUSE_CAP_D = bought("FUSE_CAP_D", 16.0, GUESS)
FUSE_DEPTH = bought("FUSE_DEPTH", 38.0, GUESS)
MAIN_SWITCH = bought("MAIN_SWITCH", (22.0, 30.0), GUESS, "Cutout")
MAIN_SWITCH_BEZEL = bought("MAIN_SWITCH_BEZEL", (25.0, 32.0), GUESS)
MAIN_SWITCH_DEPTH = bought("MAIN_SWITCH_DEPTH", 35.0, GUESS)
CORD_HOLE_D = bought("CORD_HOLE_D", 22.2, DATASHEET, "Heyco SR 7W-2")
CORD_D = bought("CORD_D", 9.4, DATASHEET, "14/3 SJT")
HIGH_LIMIT = bought("HIGH_LIMIT", (34.0, 50.0, 59.2), DATASHEET, "Selco CAP-MR: width, height, overall depth. It lies on its side")
HIGH_LIMIT_HOLE_D = bought("HIGH_LIMIT_HOLE_D", 10.5, GUESS, "M10 reset bushing")
HIGH_LIMIT_KNOB = bought("HIGH_LIMIT_KNOB", 12.0, GUESS, "Reset knob outside the panel")
BULB = bought("BULB", (4.8, 76.0), DATASHEET, "High-limit bulb: diameter and length")
CAPILLARY = bought("CAPILLARY", (1.5, 914.0), GUESS, "Diameter and length. The length is published")
THERMOSTAT_70 = bought("THERMOSTAT_70", (16.0, 12.0, 31.0, 23.8), GUESS,
                       "Automatic reset: diameter, height to the terminals, bracket length, hole pitch. The bracket is a guess")
BOARDS = {   # generic sample boards: width (X), depth (Y), thickness
    "large_board": dict(size=(170.0, 100.0, 1.6)),
    "small_board": dict(size=(30.0, 80.0, 1.6)),
}

# ================================================================ front panel
# The panel is a shallow pan. It sits inside the oven's strip box, above the
# floor that carries the front feet. Its face is flush with the strip face.
PANEL_GAP = 0.5
PANEL_W = BODY_W - 2 * (SKIN_T + PANEL_GAP)
PANEL_Z0 = STRIP_Z0 + SKIN_T + PANEL_GAP
PANEL_Z1 = STRIP_Z1 - PANEL_GAP
PANEL_H = PANEL_Z1 - PANEL_Z0
PANEL_ZC = (PANEL_Z0 + PANEL_Z1) / 2
PANEL_FLANGE = 15.0                         # outside length, bent toward the rear
PANEL_FLANGE_END = 24.0                     # the bends stop this far from each panel end. A welded bar continues the flange
PANEL_RELIEF_W = 0.6                         # slit beside each flange end. The weld fills it
PANEL_EDGE_R = SETBACK                      # outside radius of the bends. The corners are ground to the same radius
PANEL_X0, PANEL_X1 = -PANEL_W / 2, PANEL_W / 2
PANEL_Y1 = T                                # rear face of the panel sheet

# Four M3 ISO 10642 flat-head socket screws, level with the panel face.
# The head is 1.86 deep and the sheet is 1.52. The tip of the cone passes into
# the nut behind, so each nut has a small countersink too.
PANEL_CSK = (6.72, 1.86, 5.8)               # head: sharp diameter, depth and real diameter
PANEL_HEX = (2.0, 1.1)                      # socket: across flats and least depth
PANEL_NUT_CSK_D = 3.9                       # countersink in the mouth of each nut
PANEL_SCREW_L = 8.0                         # over the head
M3_NUT_HEAD = (6.35, 1.5)                   # clinch nut behind the sheet: diameter and height
PANEL_SCREW_ROOM = 8.0                      # clear circle around each screw, for the layout
PANEL_SCREW_IN = (8.0, 7.0)                 # screw center from the end, and from top and bottom
PANEL_SCREWS = [(sx * (PANEL_X1 - PANEL_SCREW_IN[0]), z)
                for sx in (-1, 1) for z in (PANEL_Z0 + PANEL_SCREW_IN[1], PANEL_Z1 - PANEL_SCREW_IN[1])]

# Controls, placed from the right end toward the left.
ESTOP_X = PANEL_X1 - PANEL_SCREW_IN[0] - PANEL_SCREW_ROOM / 2 - 11.0 - ESTOP_RING[0] / 2
ESTOP_Z = PANEL_ZC
# An insulating box around the contact blocks. Flame-rated polypropylene sheet, 0.43 thick.
ESTOP_LINER_T, ESTOP_LINER_GAP = 0.43, 0.02
ESTOP_LINER_Y = (3.0, 53.0)                 # the rear part is a hood over the terminals and wires
PANEL_DIVIDER_X = ESTOP_X - ESTOP_BODY[0] / 2 - 23.0       # grounded barrier, mains on its right
GROUND_STUD_HOLE_D = 0.162 * _IN             # M4 flush stud, FH-M4
GROUND_STUD = ((PANEL_DIVIDER_X + T + ESTOP_X - ESTOP_BODY[0] / 2) / 2, ESTOP_Z)     # midway between the divider and the stop
GROUND_STUD_NUT = 7.6                       # diameter. A socket needs 5 more on each side
BTN_PITCH = 32.0
STOP_X = PANEL_DIVIDER_X - BTN_BODY[0] / 2 - 13.0
START_X = STOP_X - BTN_PITCH
BTN_Z = PANEL_Z0 + 22.0
ENC_X = START_X - 40.0
ENC_Z = BTN_Z

VFD_TO_ENC = 4.0                            # display board to encoder board
VFD_X = ENC_X - ENC_BOARD[0] / 2 - VFD_TO_ENC - VFD_BOARD[0] / 2
VFD_Z = PANEL_Z0 + 25.0                     # center of the lit area, the glass and the board
WINDOW_CUT = (VFD_LIT[0] + 9.0, VFD_LIT[1] + 6.6, 2.0)      # width, height, corner radius
LENS = (WINDOW_CUT[0] + 12.0, WINDOW_CUT[1] + 7.0, 2.0)     # width, height, thickness
LENS_GAP = 1.0
VFD_TUBE_Y = PANEL_Y1 + LENS[2] + LENS_GAP                  # front of the glass tube
VFD_BOARD_Y = VFD_TUBE_Y + VFD_FRONT                        # front face of the board
VFD_STANDOFF_L = VFD_BOARD_Y - PANEL_Y1
VFD_HOLES = [(VFD_X + sx * (VFD_BOARD[0] / 2 - VFD_HOLE_IN), VFD_Z + VFD_BOARD[1] / 2 - VFD_HOLE_DOWN)
             for sx in (-1, 1)]
VFD_STUD_HOLE_D = 0.124 * _IN               # M3 flush stud, FH-M3
# The left stud is pressed into the panel and locates the board. The right stud
# is pressed into a small slide plate behind the panel. The plate has a slot, and
# a second panel stud clamps it. The slot takes up the error in the hole spacing.
VFD_SLOT_PLAY = 1.0                         # least travel to each side
VFD_SLIDE = (13.0, 27.0, 6.5)               # plate width and height, and stud center to the plate's top and bottom
VFD_SLIDE_STUD = (VFD_HOLES[1][0], VFD_HOLES[1][1] - VFD_SLIDE[1] + 2 * VFD_SLIDE[2])
VFD_PANEL_STUDS = [VFD_HOLES[0], VFD_SLIDE_STUD]            # flush studs pressed into the panel
VFD_SLOT = (M3_CLEAR + 2 * VFD_SLOT_PLAY, M3_CLEAR)         # slot width and height
ADAPTER_X = VFD_X - VFD_BOARD[0] / 2 + VFD_CN1[0]
ADAPTER_Y = VFD_BOARD_Y + VFD_BOARD[2] + ADAPTER_GAP        # front face of the adapter board
ADAPTER_PIN_Z = VFD_Z - VFD_BOARD[1] / 2 + VFD_CN1[1]       # header center. The adapter board reaches up from it

ENC_BODY_Y = PANEL_Y1                       # the encoder body touches the panel's rear face
ENC_BOARD_Y = ENC_BODY_Y + ENC_BODY[2]      # front face of the encoder board
KNOB_Y0 = -KNOB_GAP - KNOB[1]               # front of the knob

# How far each part reaches behind Y=0, with room for its wires.
WIRE_ROOM = 12.0
PANEL_DEPTHS = {
    "display": max(VFD_BOARD_Y + VFD_BOARD[2] + VFD_REAR, ADAPTER_Y - ADAPTER_GAP + ADAPTER_H) + 5.0,
    "encoder": PANEL_Y1 - ENC_SHAFT[1] + ENC_DEPTH + 5.0,
    "buttons": BTN_BODY[1] + WIRE_ROOM,
    "emergency stop": ESTOP_BODY[2] + WIRE_ROOM,
}
PANEL_DEPTH_NEED = max(PANEL_DEPTHS.values())

# Brackets that hold the panel. Each is an L with M3 clinch nuts, inside the strip box.
PANEL_MOUNT_TAB = 21.0                      # leg behind the panel face, along X
PANEL_MOUNT_INSET = 2.0                     # bracket edge to the panel edge. The welded corner bars go here
PANEL_MOUNT_LEG = 32.0                      # leg along the strip box side, along Y
PANEL_MOUNT_SCREW_Y = PANEL_Y1 + 20.0       # two screws through the oven's side skin
PANEL_MOUNT_SCREW_Z = (PANEL_ZC - 12.0, PANEL_ZC + 12.0)

# ================================================================ electronics bay
# All electronics stand on one flat steel tray. The tray, the divider, four
# legs and the heat shield are screwed together on the bench. The unit then
# slides in through the strip opening, so it is lower than the lip.
STRIP_FLOOR_Z = BAY_FLOOR_Z
TRAY_X1 = 190.0                             # half width. The tray passes between the foot bolts
TRAY_Y = (18.0, 442.0)
TRAY_Z1 = BAY_FLOOR_Z + T                   # top face. Every part stands on it
HEAT_SHIELD_X = (-204.0, 204.0)
HEAT_SHIELD_Y = (BODY_FRONT_Y + 2.0, 443.0)
HEAT_SHIELD_SLIDE = 1.6                     # screw heads to the lip, while the unit slides in
HEAT_SHIELD_Z = min(LIP_Z0 - HEAT_SHIELD_SLIDE - M4_HEAD_H, BAY_TOP_Z - 5.0)      # top face. The air gap is above it
HEAT_SHIELD_DROP = 10.0                     # side flanges, bent down
# Three ledges on the oven body close the space around the heat shield. A silicone
# foam strip under each ledge presses on the shield's top face. The ledges stay in the
# oven when the electronics unit slides out.
LEDGE_Z = LIP_Z0                            # lower face of the side ledges
LEDGE_X = 196.0                             # inner edge of the side ledges
LEDGE_Y = (BODY_FRONT_Y + SKIN_T, BODY_REAR_Y - 2 * SKIN_T - 0.5)
LEDGE_FLANGE, LEDGE_RIVET_V = 17.0, 12.5    # flange against the oven's side: length, and rivet center from the lower face
LEDGE_RIVETS = [(y, LEDGE_Z + LEDGE_RIVET_V) for y in (80.0, 250.0, 420.0)]           # Y, Z on both sides
LEDGE_FRONT = (225.0, 22.0, 10.0)           # front ledge: half length, depth and flange. It lies on the side ledges
LEDGE_FRONT_RIVETS = [(sx * 212.0, LEDGE_Y[0] + 13.0) for sx in (-1, 1)]
LEDGE_NOTCH = (211.0, 437.0)                # the rear corner is cut away inside this X and behind this Y, for the adapter screws
SHIELD_NOTCH = (82.0, 106.0, 424.0)         # x0, x1 and front edge. Open to the rear, for the heater and fan wires and the capillary
WALL_TOP_Z = HEAT_SHIELD_Z - SHIELD_T       # the shield rests on this face

# The divider is one folded sheet. Seen from above it has three walls: beside
# the emergency stop, across the bay behind the panel, and back to the rear.
PANEL_DIVIDER_Y = (PANEL_Y1 + 0.5, 78.0)
PANEL_DIVIDER_Z0 = PANEL_Z0 + T             # lower edge of the front part, above the panel flange
DIVIDER_TRIM_Z1 = PANEL_Z1 - T - 0.4        # the rubber edge trim closes the gap under the panel's top flange
DIVIDER_Y = PANEL_DIVIDER_Y[1]              # rear face of the cross wall
DIVIDER_X = -50.0                           # left face of the long wall. Mains is on its right
DIVIDER_Y1 = 440.0
WALL_FLANGE, WALL_NUT_V = 24.0, 14.3        # foot and top flange: length, and nut center from the wall's outer face
FRONT_FOOT_Y = (24.0, 70.0)
FRONT_TOP_Y = (48.0, 70.0)
LONG_SPANS = ((92.0, 212.0), (334.0, 436.0))          # feet and top flanges of the long wall. The fans are between them
SHIELD_LEG_X = TRAY_X1 - 1.0                # outer face
SHIELD_LEG_W = 30.0
SHIELD_LEGS = [(-1, 50.0), (-1, 270.0), (1, 84.0), (1, 350.0)]        # side, front edge
_leg_nut_x = SHIELD_LEG_X - WALL_NUT_V
# Screws through the shield, into nuts in the top flanges.
SHIELD_SCREWS = [(PANEL_DIVIDER_X + T - WALL_NUT_V, 59.0), (DIVIDER_X + T - WALL_NUT_V, 130.0), (DIVIDER_X + T - WALL_NUT_V, 390.0)] + [
    (sx * _leg_nut_x, y + SHIELD_LEG_W / 2) for sx, y in SHIELD_LEGS]
# M4 flush studs in the tray, for the feet of the divider and the legs.
WALL_STUDS = [(PANEL_DIVIDER_X + T - WALL_NUT_V, 47.0), *(
    (DIVIDER_X + WALL_NUT_V, y) for y in (110.0, 198.0, 348.0, 424.0))] + [
    (sx * _leg_nut_x, y + SHIELD_LEG_W / 2) for sx, y in SHIELD_LEGS]
TRAY_STUD_HOLE_D = 0.162 * _IN              # FH-M4
# M4 screws up through the oven floor, into clinch nuts in the tray.
TRAY_SCREWS = [(-150.0, 62.0), (170.0, 62.0), (-130.0, 290.0), (0.0, 281.0), (177.0, 281.0), (177.0, 400.0)]

# ---- printed artwork. x is the anchor, z is the baseline or center. cap is the capital height.
FONT = "assets/fonts/Jost-600.ttf"
LOGO_JSON = "assets/logos/circuit_stitch_bold.json"
LOGO_H = 25.0                               # USER REQUIREMENT. Do not change
LOGO_ASPECT = 85.7431 / 64.3036             # width over height of the artwork
LOGO_W = LOGO_H * LOGO_ASPECT
INK_T = 0.05
WINDOW_X0 = VFD_X - WINDOW_CUT[0] / 2
WINDOW_X1 = VFD_X + WINDOW_CUT[0] / 2
WINDOW_Z0, WINDOW_Z1 = VFD_Z - WINDOW_CUT[1] / 2, VFD_Z + WINDOW_CUT[1] / 2
# The logo is centered between the left screws and the first divider line.
PRINT_LINE1_X = WINDOW_X0 - 9.0
_logo_left = PANEL_X0 + PANEL_SCREW_IN[0] + PANEL_SCREW_ROOM / 2
LOGO_X = (_logo_left + PRINT_LINE1_X) / 2
LOGO_Z = PANEL_ZC
PRINT_LINES = [(x, PANEL_Z0 + 8.0, PANEL_Z1 - 8.0, 0.35) for x in (PRINT_LINE1_X,)] + [
    (x, PANEL_Z0 + 8.0, PANEL_Z0 + 36.0, 0.35)
    for x in ((WINDOW_X1 + ENC_X - KNOB[0] / 2) / 2, (ENC_X + KNOB[0] / 2 + START_X - BTN_HEAD[0] / 2) / 2,
              PANEL_DIVIDER_X)]
TITLE_Z = WINDOW_Z1 + 5.0                   # baseline of the title row
TITLE_CAP = 6.5
SUBTITLE_CAP = 2.8
LABEL_CAP = 2.4
LABEL_Z = PANEL_Z0 + 37.6                   # baseline of SELECT, START and STOP
PRINT_TEXT = [
    dict(name="print_title", text="NUFLOW", x=WINDOW_X0, z=TITLE_Z, cap=TITLE_CAP, align="LEFT",
         width=48.0, ink="ink_black"),
    dict(name="print_subtitle", text="REFLOW SYSTEM", x=WINDOW_X0 + 55.0, z=TITLE_Z, cap=SUBTITLE_CAP,
         align="LEFT", width=43.0, ink="ink_black"),
    dict(name="print_select", text="SELECT", x=ENC_X, z=LABEL_Z, cap=LABEL_CAP, align="CENTER",
         width=13.5, ink="ink_black"),
    dict(name="print_start", text="START", x=START_X, z=LABEL_Z, cap=LABEL_CAP, align="CENTER",
         width=11.0, ink="ink_black"),
    dict(name="print_stop", text="STOP", x=STOP_X, z=LABEL_Z, cap=LABEL_CAP, align="CENTER",
         width=9.0, ink="ink_black"),
]
STRIPE_X = (WINDOW_X0 + 104.0, PANEL_DIVIDER_X)
STRIPE_H, STRIPE_GAP = 1.5, 0.6
STRIPE_TOP = PANEL_Z1 - 4.0
STRIPES = [(ink, STRIPE_TOP - i * (STRIPE_H + STRIPE_GAP) - STRIPE_H, STRIPE_TOP - i * (STRIPE_H + STRIPE_GAP))
           for i, ink in enumerate(("ink_red", "ink_orange", "ink_yellow"))]     # ink, z0, z1
# Text on the yellow ring, on a circle around the emergency stop.
RING_TEXT = dict(top="EMERGENCY", bottom="STOP", radius=19.5, cap=3.6, ink="ink_black")

# ---- display text: the REFLOW production screen in docs/firmware.md. Each row is exactly 40 characters.
# The renderer gets it through scene.json.
DISPLAY_TEXT = ("03 SMALL BOARD  REFLOW        PROD 03:42", "AIR 238C  SET 245C  CHECK 237C  HEAT 78%")
SHOW_BOARD = "large_board"

# ================================================================ warning plate on the door
# An enameled plate, centered in the band between the window border and the door's
# lower edge. Two blind rivets hold it to the door skin.
WARN_LINES = ("SOLDER OVEN", "NOT FOR FOOD")                # USER REQUIREMENT. No other text
WARN_PLATE = (128.0, 28.0, 3.0)             # width, height, corner radius
WARN_T = MATERIALS["ss304_20ga_yellow"]["t"]
WARN_BAND = (DOOR_BOTTOM, WINDOW_ZC - WINDOW_H / 2)         # lower and upper limits
WARN_ZC = sum(WARN_BAND) / 2
WARN_CAP, WARN_LINE_GAP, WARN_TRACK = 8.0, 3.6, 1.3         # capital height, space between lines and between letters
WARN_RULE = (12.0, 16.0, 0.6)               # each upright rule: distance from the plate's end, height, width
WARN_RIVET = (3.2, 6.4, 1.0)                # shank diameter, head diameter and height. 304 stainless
WARN_RIVET_BLIND = (4.6, 5.5)               # set end behind the skin: diameter and length
WARN_RIVET_HOLE_D = 3.3                     # in the plate and the door skin
WARN_RIVETS = [(sx * (WARN_PLATE[0] / 2 - 6.5), WARN_ZC) for sx in (-1, 1)]

# ================================================================ inside the chamber
BOARD_CLEAR_BELOW, BOARD_CLEAR_ABOVE = 15.0, 25.0
BOARD_GOAL = (250.0, 200.0)                 # goal area, X by Y
BOARD_MIN = (170.0, 100.0)                  # large_board

# Baffle: a plate with a center intake, a collar and a smaller shield ahead of the intake.
BAFFLE_GAP = 35.0                           # rear chamber wall to the plate's rear face
BAFFLE_SIDE_GAP = 33.0                      # plate edge to the chamber side walls
BAFFLE_TOP_GAP = 20.0                       # plate edge to the chamber floor and ceiling
BAFFLE_W = CHAMBER_W - 2 * BAFFLE_SIDE_GAP
BAFFLE_H = CHAMBER_H - 2 * BAFFLE_TOP_GAP
BAFFLE_Y1 = CHAMBER_Y1 - BAFFLE_GAP         # rear face
BAFFLE_Y0 = BAFFLE_Y1 - SS_T                # front face
BAFFLE_FLANGE = 10.0                        # top and bottom stiffeners, bent toward the door
BAFFLE_INTAKE_D = 100.0
BAFFLE_COLLAR = (BAFFLE_INTAKE_D, 1.0, BAFFLE_GAP - 3.0)    # outside diameter, wall, length
BAFFLE_SHIELD = (200.0, 150.0)              # intake shield, X by Z
BAFFLE_SHIELD_GAP = 25.0
BAFFLE_SHIELD_Y1 = BAFFLE_Y0 - BAFFLE_SHIELD_GAP            # rear face of the shield
BAFFLE_SHIELD_Y0 = BAFFLE_SHIELD_Y1 - SS_T
BAFFLE_STANDOFFS = [(FAN_X + sx * (BAFFLE_W / 2 - 15.0), CHAMBER_ZC + sz * (BAFFLE_H / 2 - 22.0))
                    for sx in (-1, 1) for sz in (-1, 1)]
SHIELD_STANDOFFS = [(FAN_X + sx * (BAFFLE_SHIELD[0] / 2 - 12.0), FAN_Z + sz * (BAFFLE_SHIELD[1] / 2 - 12.0))
                    for sx in (-1, 1) for sz in (-1, 1)]
STANDOFF_D = 8.0

# Board support: two crossbars rest on the lowest rack guides. Two rails slide on them.
# The bars, rails and stops go in and out as one frame. Notches in the bars hold
# the frame on the guide wires. Collars on the wires, at the rear bar, hold it along Y.
FRAME_SIDE_CLEAR = 3.0                      # bar end to a rack upright
CROSSBAR_L = CHAMBER_W - 2 * RACK_WIRE_D - 2 * FRAME_SIDE_CLEAR
CROSSBAR_NOTCH = (6.0, 3.0)                 # width and depth, in the lower edge of each leg
CROSSBAR_W = 30.0                           # along Y
CROSSBAR_H = CUTOUT_TO_BEND + CROSSBAR_NOTCH[1]             # outside height, legs down
CROSSBAR_Z0 = RACK_Z[0] - CROSSBAR_NOTCH[1]                 # lower edge of the legs. The notches rest on the wires
RACK_WIRE_X = CHAMBER_XR - RACK_GUIDE_IN + RACK_WIRE_D / 2  # center of each guide wire
CROSSBAR_TOP = CROSSBAR_Z0 + CROSSBAR_H
BOARD_YC = BAFFLE_SHIELD_Y0 - 15.0 - BOARD_GOAL[1] / 2      # center of the board area
CROSSBAR_Y = (BOARD_YC - 80.0, BOARD_YC + 80.0)             # centers
FRAME_COLLAR = (10.0, 5.0)                  # shaft collar on the guide wire: diameter and width
FRAME_COLLAR_Y = [CROSSBAR_Y[1] + s * (CROSSBAR_W / 2 + 0.5 + FRAME_COLLAR[1] / 2) for s in (-1, 1)]
RAIL_L = BOARD_GOAL[1] + 5.0
RAIL_FOOT, RAIL_LEDGE = 18.0, 8.0           # outside lengths: foot points out, ledge points in
RAIL_H = 24.0                               # crossbar top to the ledge top
RAIL_FOOT_SCREW_V = CUTOUT_TO_BEND + M4_CLEAR / 2 + 0.05    # screw center to the web's inner face
# Crossbar slot, from center to each side. The rails can open to the goal width.
RAIL_SLOT_X = (12.0, (BOARD_GOAL[0] + 0.8) / 2 + RAIL_FOOT_SCREW_V + 0.5)
RAIL_SLOT_W = M4_CLEAR
BOARD_Z0 = CROSSBAR_TOP + RAIL_H            # underside of the board
SHOW = BOARDS[SHOW_BOARD]
RAIL_OPENING = SHOW["size"][0] + 0.8        # web to web
RAIL_WEB_X = RAIL_OPENING / 2               # inner face of each web
RAIL_FOOT_SCREW_X = RAIL_WEB_X + RAIL_FOOT_SCREW_V

AIR_TC = (-(BOARD_GOAL[0] / 2 + 25.0), BOARD_YC, BOARD_Z0)          # control bead, U2
CHECK_TC = (AIR_TC[0], AIR_TC[1] + 15.0, AIR_TC[2])                 # second air bead
TC_BEAD_D = 1.5
TC_PORT = (-CHAMBER_XR, AIR_TC[1] + 7.5, AIR_TC[2])                 # hole in the left wall
TC_PORT_D = 10.0
BULB_POS = (FAN_X, CHAMBER_Y1 - 12.0, FAN_Z + BAFFLE_H / 2 - 8.0)   # center. The bulb lies along X
# Blind rivets hold the clips. The sizes are those of WARN_RIVET.
CLIP_RIVET_BLIND = 3.5                      # set end behind the sheet. GUESS
TC_CLIP_RIVET = (TC_PORT[1], TC_PORT[2] - 15.0)             # Y, Z in the left wall
BULB_CLIP_RIVETS = [(BULB_POS[0] + s * BULB[1] * 0.33, BULB_POS[2] + 7.0) for s in (-1, 1)]      # X, Z in the rear wall
BULB_PORT = (FAN_X + BAFFLE_W / 2 - 25.0, CHAMBER_Y1, BULB_POS[2])  # hole in the rear wall

# ================================================================ door switches
# The assembly is on the outside of the right wall. The plungers point at the door (-Y).
# The striker reaches rearward past the gap between the door and the body. The
# switches then sit behind the hot air that leaves the gap and the door's vents.
DS_SETBACK = 60.0                           # rear face of the door to the striker wing
STRIKER_Y = DOOR_T + DS_SETBACK             # rear face of the striker wing, door closed
DS_OT_SET = 2.5                             # overtravel with the door closed
DS_THREAD_BASE_Y = STRIKER_Y + Z15_OP - DS_OT_SET
DS_HOLE_Y = DS_THREAD_BASE_Y + Z15_THREAD_BASE              # body hole centerline
DS_BODY_Y1 = DS_HOLE_Y + Z15_HOLE_BOTTOM                    # rear of the body
DS_THREAD_TIP_Y = DS_THREAD_BASE_Y - Z15_THREAD[1]
DS_PLATE_Y0 = DS_THREAD_BASE_Y - 8.5        # front face of the bracket plate
DS_PITCH = 25.0
DS_Z = DOOR_Z0 + 0.70 * DOOR_H              # plunger height
DS_X = (BODY_W / 2 + T + 2.5 + Z15_BODY[1] / 2, BODY_W / 2 + T + 2.5 + Z15_BODY[1] / 2 + DS_PITCH)
DS_NAMES = ("mains, contactor coil", "low voltage, PC14")   # same order as DS_X
DS_BARRIER_X = sum(DS_X) / 2                # center of the grounded barrier
# The body runs along Z. Its long end points down.
DS_BODY_Z = (DS_Z - Z15_PLUNGER_FAR - Z15_HOLE_END,
             DS_Z - Z15_PLUNGER_FAR - Z15_HOLE_END + Z15_BODY[0])
DS_COVER_X1 = DS_X[1] + Z15_BODY[1] / 2 + 5.0 + T           # outer face
DS_COVER_Y = (DS_PLATE_Y0 + T, DS_BODY_Y1 + Z15_TERM + 22.0)
DS_COVER_Z = (DS_BODY_Z[0] - 14.0, DS_BODY_Z[1] + 10.0)
DS_BRACKET_LEG = DS_COVER_Y[1] - 8.0 - DS_PLATE_Y0          # leg along the oven side
DS_BRACKET_Z = (DS_COVER_Z[0] + T + 0.5, DS_COVER_Z[1] - T - 0.5)
STRIKER_X1 = DS_X[1] + 12.0
STRIKER_LEG_Y0 = 5.0                        # front edge of the leg on the door side
STRIKER_GAP = 1.5                           # washers hold the leg off the door, so it clears the body side
# The screws go between the door's side vent slots, into M4 rivet nuts.
_lands = sorted(((a + b) / 2 for a, b in zip(DOOR_SIDE_SLOT_Z, DOOR_SIDE_SLOT_Z[1:])), key=lambda z: abs(z - DS_Z))[:2]
STRIKER_SCREWS = [(DOOR_T - 12.35, z) for z in sorted(_lands)]      # Y, Z
STRIKER_Z = (min(DS_Z - 12.0, STRIKER_SCREWS[0][1] - 7.0), max(DS_Z + 12.0, STRIKER_SCREWS[1][1] + 7.0))
# Fixed stops on the body front. They touch the door before the plungers run out of travel.
DOOR_STOP_D = 12.0
DOOR_STOP_BORE = (8.6, 4.0)                 # counterbore for an M4 screw head. The screw goes into a rivet nut in the body front
DOOR_STOPS = [(sx * (BODY_W / 2 - 14.0), DOOR_Z1 - 22.0) for sx in (-1, 1)]
DOOR_STOP_Y = (DOOR_T, BODY_FRONT_Y)

# Screws through the oven's right side, into M4 rivet nuts. Y, Z.
_ear_y = (DS_COVER_Y[0] + 3.0, DS_COVER_Y[1] - 8.0)
DS_EAR, DS_EAR_HOLE_V = 20.0, 13.0          # ears of the switch cover
DS_EAR_SPAN = {"top": _ear_y, "bottom": _ear_y}
DS_EAR_Z = {"top": DS_COVER_Z[1] - T + DS_EAR_HOLE_V, "bottom": DS_COVER_Z[0] + T - DS_EAR_HOLE_V}
DS_EAR_SCREWS = [(y, DS_EAR_Z[k]) for k, (a, b) in DS_EAR_SPAN.items() for y in (a + 7.0, b - 7.0)]
DS_LEG_TOP = DS_Z - Z15_PANEL_HOLE / 2 - 6.0        # the bracket leg stops below the first switch hole
DS_LEG_SCREWS = [(DS_BODY_Y1 + Z15_TERM + 6.5, DS_BRACKET_Z[0] + 6.5), (DS_BODY_Y1 + Z15_TERM + 6.5, DS_LEG_TOP - 8.0),
                 (DS_PLATE_Y0 + 16.0, DS_BRACKET_Z[0] + 6.5)]
# Two sleeves carry the switch wires through the oven's side, inside the cover.
# They run down between the skin and the chamber insulation, into the bay.
DOOR_LEAD_D = 8.0                           # sleeve, rated for the heat beside the insulation
DOOR_LEAD_HOLE = 10.0                       # hole in the skin and the barrier, with a grommet
DOOR_LEAD_Y = DS_COVER_Y[1] - T - 10.3
DOOR_LEAD_Z = {"door_lead_mains": DS_LEG_TOP + 27.5, "door_lead_lv": DS_LEG_TOP + 8.5}
DOOR_LEAD_X = BODY_W / 2 - SKIN_T - 17.7    # center, inside the body
DOOR_LEAD_MAINS_X = 184.0                   # end of the mains lead, in the bay
# The low-voltage lead crosses behind the emergency stop and enters the divider here.
DOOR_LV_CROSSING = (63.0, 44.0)             # Y, Z
DOOR_LEAD_DOWN_Y = {"door_lead_mains": DOOR_LEAD_Y + 18.0, "door_lead_lv": DOOR_LEAD_Y - 18.0}      # where each lead runs down
DOOR_LEDGE_HOLE = 12.0                      # hole in the right ledge, with a grommet
TC_LEAD_AT = (-(CHAMBER_XR + CHAMBER_T + INSUL_T + 11.0), TC_PORT[1])       # where the thermocouple leads run down, X and Y
TC_LEDGE_HOLE = 20.0                        # hole in the left ledge. A mini plug passes, then a split plug closes it

# ================================================================ bay contents
GROUND_Z = 0.0                              # the bench. The oven stands on its own feet
# The SSR lies on an aluminum plate. Thermal grease joins the plate to the bare tray.
SSR_PLATE = (150.0, 210.0, 6.0)
SSR_PLATE_AT = (87.0, 281.0)                # center
SSR_AT = (80.0, 281.0)
# Two finned blocks on the plate, beside the SSR. The fins run along X, with the air.
SSR_FINS = dict(x=(20.0, 155.0), y=((196.0, 246.0), (316.0, 366.0)), h=25.0, base=4.0, n=9, t=1.5, screws_x=(50.0, 125.0))
SSR_PLATE_STUDS = [(SSR_PLATE_AT[0] + sx * 65.0, SSR_PLATE_AT[1] + dy) for sx in (-1, 1) for dy in (-95.0, 0.0, 95.0)]
RELAY_Z = 52.0                              # center height. The relay lies on its side on the divider
CONTACTOR_AT = (70.0, 49.7)                 # X and Z of its center, on the rear face of the cross wall
# pos is the center in X and Y and the bottom in Z. size is X, Y, Z.
# zone is "mains" or "lv".
_fz = TRAY_Z1
_pz = TRAY_Z1 + SSR_PLATE[2]
TC_READER_STANDOFF, USB_ISO_STANDOFF, CONTROL_BOARD_STANDOFF = 24.0, 8.0, 10.0
BAY_ITEMS = {
    "ssr_plate": dict(size=SSR_PLATE, zone="mains", pos=(*SSR_PLATE_AT, _fz),
                      note="Aluminum, grounded through its studs. Thermal grease below it, on bare steel"),
    "ssr": dict(size=SSR, zone="mains", pos=(*SSR_AT, _pz), note="Schneider SSP1A125BDT with its thermal pad"),
    "thermostat_70c": dict(size=(THERMOSTAT_70[0], THERMOSTAT_70[2], THERMOSTAT_70[1]), zone="mains", pos=(120.0, 281.0, _pz),
                           note="Normally closed, opens at 70 C, closes at about 55 C. Automatic reset. The firmware latches the fault"),
    "contactor": dict(size=(CONTACTOR[0], CONTACTOR[2], CONTACTOR[1]), zone="mains",
                      pos=(CONTACTOR_AT[0], DIVIDER_Y + CONTACTOR[2] / 2, CONTACTOR_AT[1] - CONTACTOR[1] / 2),
                      note="Finder 66.82.8.120.4300: two NO poles, 30 A, AgSnO2 contacts, 120 VAC coil. Its flange is on the divider"),
    "contactor_sense": dict(size=(30.0, 24.0, 20.0), zone="mains", pos=(140.0, 130.0, _fz),
                            note="Placeholder. Turns 120 VAC from the contactor's second pole into an isolated signal. Not designed"),
    "safety_relay": dict(size=(RELAY[2] + DIN_H, RELAY[1], RELAY[0]), zone="mains",
                         pos=(DIVIDER_X + T + (RELAY[2] + DIN_H) / 2, 127.5, RELAY_Z - RELAY[0] / 2),
                         note="On its side, on a DIN rail on the divider. Its 5 V coil wires pass the divider grommet"),
    "mains_terminal_block": dict(size=(90.0, 24.0, 22.0), zone="mains", pos=(80.0, 157.0, _fz)),
    "ground_bar": dict(size=(12.0, 70.0, 16.0), zone="mains", pos=(177.0, 157.0, _fz)),
    "control_board": dict(size=(CONTROL_BOARD[0], CONTROL_BOARD[1], 10.0 + CONTROL_BOARD_H[0]), zone="lv",
                          pos=(-92.0, 132.0, _fz), note="On 10 mm standoffs. The rear end carries 120 VAC, inside a closed cover"),
    "watchdog_board": dict(size=(50.0, 70.0, 26.0), zone="lv", pos=(-155.0, 122.0, _fz),
                           note="Placeholder. The watchdog circuit is not designed, so the size is a guess"),
    "boost_converter": dict(size=(BOOST[0], BOOST[1], 6.0 + BOOST[2]), zone="lv", pos=(-155.0, 180.0, _fz),
                            note="Away from the thermocouple wires"),
    "level_shifter": dict(size=(SHIFTER[0], SHIFTER[1], 6.0 + SHIFTER[2]), zone="lv", pos=(-155.0, 212.0, _fz)),
    "usb_isolator": dict(size=(USB_ISO[0], USB_ISO[1], USB_ISO_STANDOFF + USB_ISO[2]), zone="lv", pos=(-93.0, 362.0, _fz),
                         note="A short cable joins it to usb_jack"),
    "tc_reader": dict(size=(TC_READER[1], TC_READER[0], TC_READER_STANDOFF + TC_READER[2] + TC_READER_H), zone="lv",
                      pos=(-151.0, 441.0 - TC_READER[0] / 2, _fz), note="On 24 mm standoffs. The plugs enter through the rear panel"),
}
# Two fans on the low-voltage side of the long wall. They blow across the SSR plate, toward +X.
BAY_FAN_Y = (238.0, 308.0)
BAY_FAN_Z = 48.5
BAY_FAN_HOLE_D = 37.5
for _i, _y in enumerate(BAY_FAN_Y, 1):
    BAY_ITEMS[f"bay_fan_{_i}"] = dict(size=(BAY_FAN[1], BAY_FAN[0], BAY_FAN[0]), zone="lv", pos=(DIVIDER_X - BAY_FAN[1] / 2, _y, BAY_FAN_Z - BAY_FAN[0] / 2),
                                      note="Noctua NF-A4x20 5V. It runs from the control board's 5 V supply, so it keeps running after a trip")
for _n, _y in zip(("ssr_fins_front", "ssr_fins_rear"), SSR_FINS["y"]):
    BAY_ITEMS[_n] = dict(size=(SSR_FINS["x"][1] - SSR_FINS["x"][0], _y[1] - _y[0], SSR_FINS["h"]), zone="mains",
                         pos=(sum(SSR_FINS["x"]) / 2, sum(_y) / 2, _pz), note="Aluminum extrusion on the SSR plate, with thermal grease. No part chosen")
MAIN_GROUND = (146.0, 100.0)                # M5 flush stud
MAIN_GROUND_HOLE_D = 5.0

# Vents. A 2.5 mm probe does not pass a slot.
INTAKE = dict(n=30, pitch=7.0, x0=-171.5, y=33.0, slot=(2.4, 22.0))         # in the tray, over a window in the oven floor
INTAKE_WINDOW = (-176.0, 36.0, 21.0, 45.0)                                  # x0, x1, y0, y1
EXHAUST = dict(n=22, pitch=6.0, y0=207.0, z=52.0, slot=(2.4, 34.0))         # in a plate inside the right skin
EXHAUST_WINDOW = (203.0, 337.0, 34.0, 70.0)                                 # y0, y1, z0, z1
EXHAUST_PLATE = (190.0, 350.0, 30.0, 74.0)
EXHAUST_RIVETS = [(y, z) for y in (196.0, 344.0) for z in (40.0, 64.0)]

# Rear panel. The CO-14's own panel stays. Two adapter plates lie on it: the
# right one holds the cord, the switch and the breaker, and the left one covers
# the two original openings.
_rz = 55.0
ADAPTERS = {   # plate x0, x1, z0, z1, and the openings behind it as x0, x1, z0, z1
    "rear_adapter_mains": dict(plate=(111.5, 213.0, 28.5, 81.0), openings=[(116.5, 208.0, 36.5, 73.5)]),
    "rear_adapter_lv": dict(plate=(-213.0, -111.5, 28.5, 81.0), openings=[(-186.0, -116.0, 44.0, 70.0), (-209.0, -197.0, 46.0, 64.0)]),
}
ADAPTER_SCREWS = {n: [(x, z) for x in (a["plate"][0] + 7.5, a["plate"][1] - 7.5) for z in (32.0, 77.0)] for n, a in ADAPTERS.items()}
TC_SLOT = dict(x=BAY_ITEMS["tc_reader"]["pos"][0], z=TRAY_Z1 + TC_READER_STANDOFF + TC_READER[2] + TC_READER_H / 2,
               w=2 * TC_SOCKET_PITCH + 24.0, h=14.0)
# Openings for the fittings: name, sheet, shape, x, z, size. A circle's size is a
# diameter. A rect's size is width, height and corner radius.
REAR_CUTS = [
    ("cord", "rear_adapter_mains", "circle", 194.5, _rz, CORD_HOLE_D),
    ("main_switch", "rear_adapter_mains", "rect", 167.5, _rz, (*MAIN_SWITCH, 1.0)),
    ("breaker", "rear_adapter_mains", "circle", 135.5, _rz, BREAKER_HOLE_D),
    ("high_limit_reset", "oven_rear_panel", "circle", 28.0, _rz, HIGH_LIMIT_HOLE_D),
    ("fuse_fan", "oven_rear_panel", "circle", -12.0, _rz, FUSE_HOLE_D),
    ("fuse_control", "oven_rear_panel", "circle", -34.0, _rz, FUSE_HOLE_D),
    ("thermocouples", "rear_adapter_lv", "rect", TC_SLOT["x"], TC_SLOT["z"], (TC_SLOT["w"], TC_SLOT["h"], 2.0)),
    ("usb", "rear_adapter_lv", "rect", -203.0, _rz, (*USB_JACK[:2], 1.0)),
]
# Width, height and depth of each fitting inside the panel.
REAR_BODIES = {
    "cord": (24.0, 24.0, 19.1), "main_switch": (MAIN_SWITCH_BEZEL[0], MAIN_SWITCH[1], MAIN_SWITCH_DEPTH),
    "breaker": (BREAKER[0], BREAKER[1], BREAKER_DEPTH), "fuse_control": (FUSE_CAP_D, FUSE_CAP_D, FUSE_DEPTH),
    "fuse_fan": (FUSE_CAP_D, FUSE_CAP_D, FUSE_DEPTH), "high_limit_reset": (HIGH_LIMIT[1], HIGH_LIMIT[0], HIGH_LIMIT[2] - 12.0),
    "usb": USB_JACK,
}
# The fittings are lower than the floor's rear lip, so the lip is trimmed here. x0, x1.
LIP_NOTCHES = [(115.0, 210.0), (0.5, 55.5)]
LIP_NOTCH_Z = 35.0
# Holes in the divider: name, wall, position along the wall, z, diameter.
DIVIDER_GROMMETS = [
    ("relay_coil", "long", 187.0, 57.0, 10.0),      # control_lead_lv: relay coil, SSR input and contactor state
    ("board_mains", "long", 172.0, 45.0, 12.0),     # fused 120 VAC to the control board supply
    ("door_lv", "front", *DOOR_LV_CROSSING, DOOR_LEAD_HOLE),
]
# 5 V loads, in A. The control board supply gives 2 A.
SUPPLY_5V = 2.0
LOADS_5V = {
    "display and boost converter": (0.635, "measured, docs/wiring-and-safety.md"),
    "two bay fans": (2 * BAY_FAN_A, "data sheet"),
    "safety relay coil": (0.106, "Omron G2R-1-S, 0.53 W"),
    "BlackPill, reader, encoder, shifter and SSR input": (0.15, "GUESS"),
    "watchdog and contactor sense": (0.05, "GUESS. Not designed"),
}


# ================================================================ checks
def vent_areas():
    """Return the open area of the intake, one pass through both fans, and the exhaust, mm2."""
    w, h = INTAKE["slot"]
    intake = INTAKE["n"] * (w * (h - w) + math.pi * w * w / 4)
    w, h = EXHAUST["slot"]
    exhaust = EXHAUST["n"] * (w * (h - w) + math.pi * w * w / 4)
    fans = len(BAY_FAN_Y) * math.pi / 4 * (BAY_FAN_HOLE_D ** 2 - 22.0 ** 2)         # a 22 mm hub is a guess
    return intake, fans, exhaust


SSR_W_PER_A = 1.2                           # heat of the SSR


def ssr_base_limit():
    """Highest SSR base temperature that the data sheet's derating curves imply, in C.

    The curves give load current against ambient temperature on two heatsinks,
    rated 1.7 and 2.5 C/W. The base is at ambient plus heat times that rating.
    The points were read from the graph by eye.
    """
    points = [(1.7, 80.0, 15.0), (1.7, 70.0, 19.0), (2.5, 80.0, 10.8), (2.5, 70.0, 13.9), (2.5, 60.0, 16.5)]
    return min(t + r * SSR_W_PER_A * a for r, t, a in points)


# Two cases for the estimates. Every number is a guess.
#   room   room air, C
#   flow   real fan flow over the free air value
#   leak   share of the intake air that comes from the hot space above the shield, at HOT_SPACE
#   floor  True when the tray lies on the oven floor and both shed heat from below
COOLING = {"expected": dict(room=25.0, flow=0.5, leak=0.0, floor=True),
           "worse": dict(room=30.0, flow=0.35, leak=0.05, floor=False)}
HOT_SPACE = 100.0                           # air above the heat shield, C
CHAMBER_HOT = 250.0                         # chamber floor, C


def shield_heat():
    """Heat that passes from the chamber floor through the insulation and the shield into the bay, W."""
    area = (CHAMBER_W + 2 * INSUL_T) * (CHAMBER_D + INSUL_T) * 1e-6
    # Fiber blanket at 0.06 W/mK, then the air gap, then the lower face of the shield.
    return area * (CHAMBER_HOT - 40.0) / (INSUL_T / 1000 / 0.06 + 1 / 3.2 + 1 / 8.0)


def bay_air(amps, room, flow, leak, **_):
    """Return the air temperature at the fans, over the SSR plate and at the exhaust, in C."""
    carry = len(BAY_FAN_Y) * BAY_FAN_FLOW * flow / 3600 * 1.15 * 1005                   # W/K
    left = (DIVIDER_X - HEAT_SHIELD_X[0]) / (HEAT_SHIELD_X[1] - HEAT_SHIELD_X[0])        # share of the shield over the low-voltage side
    boards = 5.0 * sum(a for a, _ in LOADS_5V.values())
    fans = room + leak * (HOT_SPACE - room) + (boards + left * shield_heat()) / carry
    out = fans + (SSR_W_PER_A * amps + (1 - left) * shield_heat()) / carry
    return fans, (fans + out) / 2, out


def ssr_plate(amps, case="expected"):
    """Estimate the SSR plate and the SSR base temperature after a long time, in C.

    Every coefficient is an estimate. Nobody has measured this. The hot shield
    above the plate cancels its radiation. The tray and the floor spread heat
    60 mm past the plate's edge. The fins count at 70 percent.
    """
    k = COOLING[case]
    w, d, _ = SSR_PLATE
    flow = len(BAY_FAN_Y) * BAY_FAN_FLOW * k["flow"] / 3600                             # m3/s
    speed = flow / ((WALL_TOP_Z - TRAY_Z1 - SSR_PLATE[2]) * d * 1e-6)

    def h_flat(length):                                                                 # laminar flow over a flat plate
        return 0.664 * math.sqrt(speed * length / 1.75e-5) * 0.89 * 0.027 / length
    h_air = h_flat(w / 1000)
    h_below = 4.0 if k["floor"] else 0.0                                                # still air below the oven
    kt = 50 * T / 1000 + (16 * SKIN_T / 1000 if k["floor"] else 0)
    m = math.sqrt((h_air + h_below) / kt)
    edge = 2 * (w + d) / 1000 * math.sqrt((h_air + h_below) * kt) * math.tanh(m * 0.06)
    top = h_air * (w * d - SSR[0] * SSR[1]) * 1e-6
    q = SSR_FINS
    length = (q["x"][1] - q["x"][0]) / 1000
    fins = 0.7 * h_flat(length) * len(q["y"]) * q["n"] * 2 * length * (q["h"] - q["base"]) / 1000
    ua = top + h_below * w * d * 1e-6 + edge + fins
    heat = SSR_W_PER_A * amps
    air = bay_air(amps, **k)[1]
    plate = air + heat / ua
    return dict(plate=plate, base=plate + 0.45 * heat, heat=heat, ua=ua, speed=speed, air=air)      # 0.45 C/W for the pad and the plate's spreading


def ssr_text():
    """The plate estimate, as one sentence for each current."""
    out = []
    for amps in (12.0, 15.0):
        a, b = ssr_plate(amps), ssr_plate(amps, "worse")
        out.append(f"At {amps:.0f} A ({a['heat']:.1f} W) the plate settles at about {a['plate']:.0f} C in {a['air']:.0f} C bay air, or "
                   f"{b['plate']:.0f} C in {b['air']:.0f} C air with weak fans, a small leak and a tray that does not touch the floor")
    return ". ".join(out) + f". The SSR base may reach {ssr_base_limit():.0f} C. The 70 C cutoff opens the contactor"


def grille_area(r0, r1):
    """Open area of the modeled grille between two radii, mm2."""
    pitch = (FAN_GRILLE_D - FAN_HUB_D) / 2 / GRILLE_RINGS
    total = 0.0
    for i in range(int(GRILLE_RINGS)):
        a = FAN_HUB_D / 2 + (i + GRILLE_SLOT[0]) * pitch
        a, b = max(a, r0), min(a + GRILLE_SLOT[1] * pitch, r1)
        if b > a:
            total += math.pi * (b * b - a * a) - GRILLE_RIBS * GRILLE_RIB_W * (b - a)
    return total


def unknowns():
    """Return (name, detail) for each question that only the real oven can answer."""
    bore = BAFFLE_INTAKE_D / 2 - BAFFLE_COLLAR[1]
    inner, outer = grille_area(0, bore), grille_area(BAFFLE_INTAKE_D / 2, FAN_GRILLE_D)
    return [("baffle airflow", f"The collar hole is {math.pi * bore ** 2 / 100:.0f} cm2, but the guessed grille behind it has only "
             f"{inner / 100:.0f} cm2 open. The grille outside the collar has {outer / 100:.0f} cm2 open. "
             "Size the collar from the measured grille and fan"),
            ("bay size", f"The layout needs {TRAY_Y[1]:.0f} of depth and {HEAT_SHIELD_Z + 5 - BAY_FLOOR_Z:.0f} of height under the chamber. "
             "Both values, and whether the space is empty, are guesses"),
            ("SSR plate temperature", ssr_text()),
            ("door switch temperature", f"The switches are rated to {Z15_TEMP_MAX:.0f} C. Nobody has measured the air beside the oven")]


def _overlap(a, b, gap=0.0):
    return a[0] - gap < b[1] and b[0] - gap < a[1]


def infrared_path():
    """Return the first straight path from the element to the board area, or None.

    The grille is ignored, so the check is stricter than the real oven.
    """
    ring = [(FAN_X + ELEMENT_D / 2 * math.cos(a), y, FAN_Z + ELEMENT_D / 2 * math.sin(a))
            for y in ELEMENT_YS for a in (2 * math.pi * i / 72 for i in range(72))]
    board = [(BOARD_GOAL[0] * i / 10, BOARD_YC + BOARD_GOAL[1] * j / 10, z)
             for i in range(-5, 6) for j in range(-5, 6) for z in (BOARD_Z0, BOARD_Z0 + 8.0)]
    for p in ring:
        for q in board:
            def at(y):
                f = (y - p[1]) / (q[1] - p[1])
                return p[0] + f * (q[0] - p[0]), p[2] + f * (q[2] - p[2])
            x, z = at(BAFFLE_Y1)
            in_hole = math.hypot(x - FAN_X, z - FAN_Z) < BAFFLE_INTAKE_D / 2
            if in_hole:     # the path must also enter the collar's rear end
                x2, z2 = at(BAFFLE_Y1 + BAFFLE_COLLAR[2])
                in_hole = math.hypot(x2 - FAN_X, z2 - FAN_Z) < BAFFLE_INTAKE_D / 2
            if abs(x - FAN_X) <= BAFFLE_W / 2 and abs(z - CHAMBER_ZC) <= BAFFLE_H / 2 and not in_hole:
                continue
            x, z = at(BAFFLE_SHIELD_Y1)
            if abs(x - FAN_X) <= BAFFLE_SHIELD[0] / 2 and abs(z - FAN_Z) <= BAFFLE_SHIELD[1] / 2:
                continue
            x, z = at(CHAMBER_Y1)
            if abs(x) > CHAMBER_XR or not CHAMBER_Z0 < z < CHAMBER_Z1:
                continue
            return p, q
    return None


def checks():
    """Return the layout checks as (name, passed, detail)."""
    out = []

    def add(name, ok, detail=""):
        out.append((name, bool(ok), detail))

    stack = FOOT_H + STRIP_H + LIP_H + DOOR_H - BODY_Z1
    add("strip, lip and door add up to the body height", abs(stack) < 3.0, f"{stack:+.1f} mm")
    add("chamber fits inside the body", CAVITY_TOP_Z > BODY_Z0 and CHAMBER_Z1 + INSUL_T < BODY_Z1
        and CHAMBER_XR + INSUL_T < BODY_W / 2 and CHAMBER_Y1 < BODY_REAR_Y)

    # Front panel, from the front.
    half = {"emergency stop": (ESTOP_X, ESTOP_RING[0] / 2), "STOP": (STOP_X, BTN_HEAD[0] / 2),
            "START": (START_X, BTN_HEAD[0] / 2), "knob": (ENC_X, KNOB[0] / 2),
            "window": (VFD_X, WINDOW_CUT[0] / 2), "logo": (LOGO_X, LOGO_W / 2),
            "left screws": (PANEL_SCREWS[0][0], PANEL_SCREW_ROOM / 2), "right screws": (PANEL_SCREWS[-1][0], PANEL_SCREW_ROOM / 2)}
    names = list(half)
    bad = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
           if _overlap((half[a][0] - half[a][1], half[a][0] + half[a][1]),
                       (half[b][0] - half[b][1], half[b][0] + half[b][1]), 4.0)]
    add("panel items are at least 4 mm apart", not bad, str(bad or ""))
    # Front panel, behind the sheet.
    back = {"emergency stop": (ESTOP_X, ESTOP_BODY[0] / 2), "divider": (PANEL_DIVIDER_X, T),
            "STOP": (STOP_X, BTN_BODY[0] / 2), "START": (START_X, BTN_BODY[0] / 2),
            "encoder board": (ENC_X, ENC_BOARD[0] / 2), "display board": (VFD_X, VFD_BOARD[0] / 2),
            "left bracket": (PANEL_X0 + PANEL_MOUNT_TAB / 2, PANEL_MOUNT_TAB / 2),
            "right bracket": (PANEL_X1 - PANEL_MOUNT_TAB / 2, PANEL_MOUNT_TAB / 2)}
    names = list(back)
    bad = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
           if _overlap((back[a][0] - back[a][1], back[a][0] + back[a][1]),
                       (back[b][0] - back[b][1], back[b][0] + back[b][1]), 3.0)]
    add("parts behind the panel are at least 3 mm apart", not bad, str(bad or ""))
    inner = (PANEL_Z0 + T, PANEL_Z1 - T)
    for name, zc, h, gap in (("display board", VFD_Z, VFD_BOARD[1], 1.0), ("emergency stop body", ESTOP_Z, ESTOP_BODY[1], 1.0),
                             ("encoder board", ENC_Z, ENC_BOARD[1], 1.0)):
        room = min(zc - h / 2 - inner[0], inner[1] - zc - h / 2)
        add(f"{name} fits between the panel flanges", room >= gap, f"{room:.2f} mm each side at worst")
    nub = VFD_Z - VFD_GLASS[1] / 2 - VFD_NUB[1]
    room = min(nub - inner[0], VFD_NUB_Y - VFD_NUB[0] / 2 + LENS_GAP, VFD_FRONT - VFD_NUB_Y - VFD_NUB[0] / 2)
    add("display nub clears the panel flange, the lens and the board", room >= VFD_NUB_CLEAR, f"{room:.2f} mm")
    room = VFD_FRONT - VFD_TUBE_T
    add("display glass stands off its board", room >= 1.0, f"{room:.1f} mm")
    add("display rows fit the lit height", VFD_ROW_PITCH + VFD_CHAR_H <= VFD_LIT_H)
    room = min(GROUND_STUD[0] - PANEL_DIVIDER_X - T, ESTOP_X - ESTOP_BODY[0] / 2 - GROUND_STUD[0]) - GROUND_STUD_NUT / 2
    add("a socket fits around the panel ground stud", room >= 5.0, f"{room:.2f} mm around the nut")
    opening = LIP_Z0 - STRIP_FLOOR_Z
    height = HEAT_SHIELD_Z + M4_HEAD_H - STRIP_FLOOR_Z
    add("tray and heat shield fit through the strip opening", height <= opening - 1.0, f"{height:.1f} mm high, {opening:.1f} open")
    cuts = {"window": (VFD_Z, WINDOW_CUT[1]), "emergency stop": (ESTOP_Z, ESTOP_HOLE_D),
            "buttons": (BTN_Z, BTN_HOLE_D), "encoder": (ENC_Z, ENC_HOLE_D)}
    worst = min(min(z - h / 2 - PANEL_Z0, PANEL_Z1 - z - h / 2) for z, h in cuts.values())
    add("panel cutouts clear the bends", worst >= CUTOUT_TO_BEND, f"{worst:.2f} mm at worst")
    ring = PANEL_H / 2 - ESTOP_RING[0] / 2
    add("yellow ring fits on the panel", ring > 0.5, f"{ring:.2f} mm above and below")
    add("logo is 25 mm tall and fits", LOGO_H == 25.0 and LOGO_H < PANEL_H - 8)
    add("title clears the panel top", TITLE_Z + TITLE_CAP < PANEL_Z1 - 2.0)
    add("labels clear the knob and stripes", ENC_Z + KNOB[0] / 2 + 1.0 < LABEL_Z
        and LABEL_Z + LABEL_CAP + 1.0 < STRIPES[-1][1])
    add("panel parts end ahead of the divider's cross wall", PANEL_DEPTH_NEED <= DIVIDER_Y - T - 5.0,
        f"needs {PANEL_DEPTH_NEED:.1f}, the wall is at {DIVIDER_Y - T:.1f}")
    add("display rows are 40 characters", all(len(r) == 40 for r in DISPLAY_TEXT))

    # Warning plate.
    room = (WARN_BAND[1] - WARN_BAND[0] - WARN_PLATE[1]) / 2
    add("warning plate fits between the window border and the door edge", room >= 3.0, f"{room:.2f} mm above and below")
    add("warning plate rivets fit behind the door skin", DOOR_BAND_D >= WARN_RIVET_BLIND[1] + 5.0,
        f"{WARN_RIVET_BLIND[1]:.1f} mm deep, {DOOR_BAND_D:.1f} assumed free")

    # Chamber.
    below = BOARD_Z0 - (CROSSBAR_TOP + SS_T + M4_HEAD_H)
    add("15 mm under the board", below >= BOARD_CLEAR_BELOW, f"{below:.1f} mm to the rail screw heads")
    above = CHAMBER_Z1 - BOARD_Z0 - SHOW["size"][2]
    add("25 mm above the board", above >= BOARD_CLEAR_ABOVE, f"{above:.1f} mm")
    front = BOARD_YC - BOARD_GOAL[1] / 2 - CHAMBER_Y0
    add("goal board area fits", BOARD_GOAL[0] / 2 + SS_T + RAIL_FOOT < CHAMBER_XR - RACK_GUIDE_IN and front > 10,
        f"{front:.1f} mm to the chamber front")
    path = infrared_path()
    add("no straight path from the element to the board area", path is None, str(path or ""))
    intake = math.pi * BAFFLE_INTAKE_D ** 2 / 4
    curtain = math.pi * BAFFLE_INTAKE_D * BAFFLE_SHIELD_GAP
    rim = CHAMBER_W * CHAMBER_H - BAFFLE_W * BAFFLE_H
    gap = 2 * (BAFFLE_W + BAFFLE_H) * BAFFLE_GAP
    add("openings around the baffle are no smaller than its collar hole", min(curtain, rim, gap) >= intake * 0.99,
        f"cm2: intake {intake / 100:.0f}, shield gap {curtain / 100:.0f}, rim {rim / 100:.0f}, behind {gap / 100:.0f}")
    side = CHAMBER_XR - RACK_WIRE_D - CROSSBAR_L / 2
    add("board frame passes the rack uprights", side >= 2.0, f"{side:.1f} mm at each end")
    rest = CROSSBAR_L / 2 - RACK_WIRE_X
    add("board frame rests on the guide wires", rest >= 1.0, f"{rest:.1f} mm past the wire centers")
    dy = min(ELEMENT_YS) - BULB_POS[1]
    gap = dy - (ELEMENT_WIRE_D + BULB[0]) / 2
    add("bulb is near the element and does not touch it", 5.0 < gap < 40.0, f"{gap:.1f} mm")
    wall = min(CHAMBER_XR - abs(AIR_TC[0]), abs(AIR_TC[0]) - BOARD_GOAL[0] / 2 - SS_T - RAIL_FOOT)
    add("air bead clears the metal", wall >= 4.0, f"{wall:.1f} mm")

    # Door switches.
    left = Z15_OT - DS_OT_SET - Z15_OP_TOL
    add("plungers keep spare travel", left >= 2.0, f"{left:.1f} mm at worst")
    add("plungers operate before the door stops", DS_OT_SET - Z15_OP_TOL >= 1.0, f"{DS_OT_SET - Z15_OP_TOL:.1f} mm at worst")
    angle = math.degrees((DS_OT_SET + Z15_OP_TOL + Z15_MD) / (DS_Z - HINGE_Z))
    add("switches open early", angle < 1.5, f"{angle:.2f} degrees at worst, {angle * math.pi / 180 * DOOR_H:.1f} mm at the door top")
    add("switch nuts fit on the thread", DS_PLATE_Y0 - Z15_NUT[1] >= DS_THREAD_TIP_Y - 0.01
        and DS_PLATE_Y0 + T + Z15_NUT[1] <= DS_THREAD_BASE_Y)
    add("switch thread clears the striker", DS_THREAD_TIP_Y > STRIKER_Y + 2.0)
    add("switches clear the handle", DS_BODY_Z[1] < HANDLE_ZC - HANDLE_H / 2 or DS_X[0] > HANDLE_W / 2)

    away = DS_PLATE_Y0 - BODY_FRONT_Y
    add("switches are behind the door gap", away >= 50.0, f"{away:.1f} mm from the gap's rear edge")

    # Electronics bay.
    add("the layout fits the bay depth", TRAY_Y[1] + 1.0 <= BAY_D and HEAT_SHIELD_Y[1] + 1.0 <= BAY_D,
        f"needs {max(TRAY_Y[1], HEAT_SHIELD_Y[1]) + 1:.0f}, assumes {BAY_D:.0f}")
    add("air gap above the heat shield", BAY_TOP_Z - HEAT_SHIELD_Z - M4_HEAD_H >= 5.0, f"{BAY_TOP_Z - HEAT_SHIELD_Z - M4_HEAD_H:.1f} mm over the screw heads")

    def span(item):
        return [(item["pos"][i] - item["size"][i] / 2, item["pos"][i] + item["size"][i] / 2) for i in (0, 1)] + [
            (item["pos"][2], item["pos"][2] + item["size"][2])]
    boxes = {n: span(i) for n, i in BAY_ITEMS.items()}
    tall = {n: b[2][1] for n, b in boxes.items()}
    worst = max(tall, key=tall.get)
    add("every part is lower than the heat shield", WALL_TOP_Z - tall[worst] >= 3.0, f"{WALL_TOP_Z - tall[worst]:.1f} mm above {worst}")
    for name, sheet, kind, x, z, size in REAR_CUTS:
        if name in REAR_BODIES:
            w, h, d = REAR_BODIES[name]
            boxes[name] = [(x - w / 2, x + w / 2), (BODY_REAR_Y - d, BODY_REAR_Y), (z - h / 2, z + h / 2)]
    boxes["long wall"] = [(DIVIDER_X, DIVIDER_X + T), (DIVIDER_Y - T, DIVIDER_Y1), (TRAY_Z1, WALL_TOP_Z)]
    boxes["cross wall"] = [(DIVIDER_X, PANEL_DIVIDER_X + T), (DIVIDER_Y - T, DIVIDER_Y), (TRAY_Z1, WALL_TOP_Z)]
    for i, (sx, y) in enumerate(SHIELD_LEGS, 1):
        boxes[f"leg {i}"] = [tuple(sorted((sx * SHIELD_LEG_X, sx * (SHIELD_LEG_X - WALL_FLANGE)))), (y, y + SHIELD_LEG_W), (TRAY_Z1, WALL_TOP_Z)]
    names = list(boxes)
    pairs = {frozenset(("ssr_plate", "ssr")), frozenset(("ssr_plate", "thermostat_70c")), frozenset(("long wall", "cross wall"))}
    bad = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
           if frozenset((a, b)) not in pairs and all(_overlap(p, q, -1e-6) for p, q in zip(boxes[a], boxes[b]))]
    add("bay contents do not overlap", not bad, str(bad or ""))
    lim = [(-TRAY_X1, TRAY_X1), (TRAY_Y[0], TRAY_Y[1]), (TRAY_Z1, WALL_TOP_Z)]
    bad = [n for n in BAY_ITEMS if any(p[0] < q[0] - 1e-6 or p[1] > q[1] + 1e-6 for p, q in zip(boxes[n], lim))]
    add("electronics stand on the tray", not bad, str(bad or ""))
    bad = [n for n, i in BAY_ITEMS.items() if (i["zone"] == "mains") != (i["pos"][0] > DIVIDER_X)
           or i["zone"] == "mains" and i["pos"][1] < DIVIDER_Y]
    add("mains and low voltage sit on their own sides", not bad, str(bad or ""))
    top = max(REAR_BODIES[n][1] / 2 + _rz for n in REAR_BODIES)
    add("rear fittings fit under the heat shield", top <= WALL_TOP_Z - 0.5, f"{WALL_TOP_Z - top:.2f} mm at the breaker")
    limit = REAR_BUMPER[3] / 2 + REAR_BUMPER[0] / 2 + 12.5
    add("rear adapter plates clear the bumpers", all(min(abs(a["plate"][0]), abs(a["plate"][1])) >= limit + 1.0 for a in ADAPTERS.values()))
    intake, fans, exhaust = vent_areas()
    add("intake is at least half of the fans' open area", intake >= 0.5 * fans, f"cm2: intake {intake / 100:.1f}, fans {fans / 100:.1f}")
    add("exhaust is no smaller than the intake", exhaust >= intake, f"cm2: exhaust {exhaust / 100:.1f}")
    add("a 2.5 mm probe does not pass a vent slot", max(INTAKE["slot"][0], EXHAUST["slot"][0]) < 2.5)
    room = LEDGE_Z - HEAT_SHIELD_Z - M4_HEAD_H
    add("shield screw heads pass under the ledges", room >= 1.0, f"{room:.1f} mm")
    add("ledges stay under the chamber insulation", LEDGE_Z + 2 * T + 2.0 <= BAY_TOP_Z, f"{BAY_TOP_Z - LEDGE_Z - 2 * T:.1f} mm")
    away = EXHAUST_WINDOW[0] - DS_COVER_Y[1]
    add("exhaust is behind and below the door switches", away >= 40.0 and EXHAUST_WINDOW[3] < DS_COVER_Z[0] - 100.0,
        f"{away:.0f} mm behind, {DS_COVER_Z[0] - EXHAUST_WINDOW[3]:.0f} mm below")
    add("exhaust is far from the intake", math.dist((INTAKE_WINDOW[1], INTAKE_WINDOW[3]), (BODY_W / 2, EXHAUST_WINDOW[0])) >= 200.0)
    total = sum(a for a, _ in LOADS_5V.values())
    add("5 V loads are under 80% of the supply", total <= 0.8 * SUPPLY_5V, f"{total:.2f} A of {SUPPLY_5V:.1f} A")
    hot, plan = ssr_plate(15.0, "worse"), ssr_plate(15.0)
    add("SSR plate stays 10 C under its cutoff at 15 A, by estimate", plan["plate"] <= 60.0, f"{plan['plate']:.0f} C in the expected case, cutoff 70 C")
    add("SSR base stays under its limit at 15 A, by estimate", hot["base"] <= ssr_base_limit(),
        f"{hot['base']:.0f} C in the worse case, limit about {ssr_base_limit():.0f} C")

    # Flush panel screws.
    d, k, _ = PANEL_CSK
    past = k - T
    room = (PANEL_NUT_CSK_D - (d - 2 * T)) / 2
    add("panel screw cone clears the nut", past <= 0 or room >= 0.05, f"cone passes the sheet by {past:.2f}, {room:.2f} free in the nut's countersink")
    add("panel nuts are far enough from the edge", PANEL_SCREW_IN[1] >= M3_PEM_TO_EDGE, f"{PANEL_SCREW_IN[1]:.1f}, needs {M3_PEM_TO_EDGE:.1f}")
    add("panel screw heads sit on flat metal", PANEL_SCREW_IN[1] - d / 2 >= PANEL_EDGE_R, f"{PANEL_SCREW_IN[1] - d / 2 - PANEL_EDGE_R:.2f} mm to the rounded edge")
    room = PANEL_SCREW_IN[1] - PANEL_MOUNT_INSET
    add("panel nuts are far enough from the bracket's edge", room >= M3_PEM_TO_EDGE, f"{room:.1f}, needs {M3_PEM_TO_EDGE:.1f}")
    return out


def to_measure(kind="oven", tags=(GUESS, DRAWING)):
    """Return (name, value, tag, note) for each value that needs a measurement, guesses first."""
    rows = [(n, r["value"], r["tag"], r["note"]) for n, r in REGISTRY.items()
            if r["kind"] == kind and r["tag"] in tags]
    return sorted(rows, key=lambda r: tags.index(r[2]))


if __name__ == "__main__":
    unknown = sorted(set(MEASURED) - set(REGISTRY))
    if unknown:
        sys.exit(f"Unknown names in the measurement file: {unknown}")
    if "--measure" in sys.argv or "--parts" in sys.argv:
        kind = "oven" if "--measure" in sys.argv else "bought"
        for name, value, tag, note in to_measure(kind):
            print(f"{tag:9} {name:18} {value!s:28} {note}")
        sys.exit()
    results = checks()
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  (' + detail + ')' if detail else ''}")
    for name, detail in unknowns():
        print(f"UNKNOWN  {name}  ({detail})")
    sys.exit(any(not ok for _, ok, _ in results))
