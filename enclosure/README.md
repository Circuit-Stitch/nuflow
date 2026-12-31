# Enclosure

This folder holds the 3D model of Nuflow: an Avantco CO-14 oven, a new front panel, and an electronics tray that fits inside the oven's own body. It also holds the sheet metal files and the renders.

**No part is ready to order.** The oven is not in hand. Its sizes are published figures, drawing estimates or guesses. Measure the oven, enter the values and run the checks again before you order or drill anything.

The mains wiring is not reviewed. See [wiring and safety](../docs/wiring-and-safety.md).

## Parts that do not fit this layout

Two earlier choices do not fit this layout. The layout uses an estimated free height of 67.4 under the chamber (`BAY_H`). The tray, heat shield and air gaps leave 46.8 of that. The real oven is not measured. [docs/parts.md](../docs/parts.md) lists the replacements.

| Part                            | Reason                                                                                 | Use                                                                                |
|---------------------------------|----------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| SSR heatsink Schneider SSP1HP08 | It is 60 deep. It is on order. Measure `BAY_H`, then check if it can replace the plate | `ssr_plate`: aluminum, 150 x 210 x 6, with two finned blocks, inside the oven body |
| Contactor ABB DP30C2P-1         | It is 62 deep                                                                          | Finder 66.82.8.120.4300, as a candidate. See [Open points](SPEC.md#open-points)    |

The electronics thermostat must also be an automatic-reset type, not the manual-reset Honeywell 2455RM. See [Electronics thermostat reset](SPEC.md#electronics-thermostat-reset).

![Front view](renders/front.png)

## What is here

| Path                                                                      | Contents                                                                    |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [SPEC.md](SPEC.md)                                                        | Layout, decisions, part list, clearances, holes to drill, assembly, service |
| `params.py`                                                               | Every size and position, with its source                                    |
| `measured.json`                                                           | Real measurements. They replace the values in `params.py`                   |
| `oven.py`, `bay.py`, `front_panel.py`, `internals.py`, `warning_plate.py` | The parts                                                                   |
| `lib.py`                                                                  | Sheet metal folding, flat patterns and exports                              |
| `assembly.py`                                                             | Writes `nuflow.FCStd`, `step/`, `dxf/` and `meshes/`                        |
| `check.py`, `test_*.py`                                                   | Checks                                                                      |
| `artwork/`                                                                | Panel print file, warning plate artwork and a full-size paper template      |
| `render/`, `renders/`                                                     | Render scripts and pictures                                                 |
| `reference/part_dimensions.md`                                            | Sources for the bought parts                                                |
| `vendor/`, `assets/`                                                      | Models from other sources, the logo and the font                            |

## Run it

You need FreeCAD on this computer. Coloring and rendering run on `purah` over ssh. No window opens.

```sh
./make.sh                                 # tests, model, templates and checks
./make.sh --quick                         # the same without the unit tests
./make.sh --color --render                # also color the FreeCAD file and render every view
python3 measure_list.py                   # oven values to measure
python3 measure_list.py --parts           # bought part values to measure
render/render_purah.sh --preview front    # one quick preview
```

## Sheet metal parts

Sizes are in mm. Black and cream parts are powder coated after bending. The bend radius and K-factor for stainless are guesses, so ask the shop.

| Part                   | Qty | Material                           | Thickness | Folded size (X x Y x Z) | Flat size     | Bends | STEP                                  | DXF                                |
|------------------------|-----|------------------------------------|-----------|-------------------------|---------------|-------|---------------------------------------|------------------------------------|
| `bay_tray`             | 1   | 16 ga A1008 steel, black           | 1.52      | 380 x 424 x 1.5         | 424 x 380     | 0     | [STEP](step/bay_tray.step)            | [DXF](dxf/bay_tray.dxf)            |
| `bay_divider`          | 1   | 16 ga A1008 steel, black           | 1.52      | 225.2 x 438 x 46.8      | 636.9 x 89.5  | 8     | [STEP](step/bay_divider.step)         | [DXF](dxf/bay_divider.dxf)         |
| `shield_leg_1` to `_4` | 4   | 16 ga A1008 steel, black           | 1.52      | 24 x 30 x 46.8          | 89.5 x 30     | 2     | [STEP](step/shield_leg_1.step)        | [DXF](dxf/shield_leg_1.dxf)        |
| `heat_shield`          | 1   | 20 ga 304 stainless                | 0.91      | 408 x 398 x 10          | 424.8 x 398   | 2     | [STEP](step/heat_shield.step)         | [DXF](dxf/heat_shield.dxf)         |
| `bay_ledge_left`       | 1   | 16 ga A1008 steel, black           | 1.52      | 40.7 x 403.1 x 17       | 403.1 x 55.0  | 1     | [STEP](step/bay_ledge_left.step)      | [DXF](dxf/bay_ledge_left.dxf)      |
| `bay_ledge_right`      | 1   | 16 ga A1008 steel, black           | 1.52      | 40.7 x 403.1 x 17       | 403.1 x 55.0  | 1     | [STEP](step/bay_ledge_right.step)     | [DXF](dxf/bay_ledge_right.dxf)     |
| `bay_ledge_front`      | 1   | 16 ga A1008 steel, black           | 1.52      | 450 x 22 x 10           | 450 x 29.3    | 1     | [STEP](step/bay_ledge_front.step)     | [DXF](dxf/bay_ledge_front.dxf)     |
| `exhaust_grille`       | 1   | 16 ga A1008 steel, black           | 1.52      | 1.5 x 160 x 44          | 160 x 44      | 0     | [STEP](step/exhaust_grille.step)      | [DXF](dxf/exhaust_grille.dxf)      |
| `rear_adapter_mains`   | 1   | 16 ga A1008 steel, black           | 1.52      | 101.5 x 1.5 x 52.5      | 101.5 x 52.5  | 0     | [STEP](step/rear_adapter_mains.step)  | [DXF](dxf/rear_adapter_mains.dxf)  |
| `rear_adapter_lv`      | 1   | 16 ga A1008 steel, black           | 1.52      | 101.5 x 1.5 x 52.5      | 101.5 x 52.5  | 0     | [STEP](step/rear_adapter_lv.step)     | [DXF](dxf/rear_adapter_lv.dxf)     |
| `front_panel`          | 1   | 16 ga A1008 steel, cream           | 1.52      | 472.4 x 15 x 52.2       | 472.4 x 76.9  | 2     | [STEP](step/front_panel.step)         | [DXF](dxf/front_panel.dxf)         |
| `panel_mount_left`     | 1   | 16 ga A1008 steel, black           | 1.52      | 21.5 x 32 x 48.2        | 50.8 x 48.2   | 1     | [STEP](step/panel_mount_left.step)    | [DXF](dxf/panel_mount_left.dxf)    |
| `panel_mount_right`    | 1   | 16 ga A1008 steel, black           | 1.52      | 21.5 x 32 x 48.2        | 50.8 x 48.2   | 1     | [STEP](step/panel_mount_right.step)   | [DXF](dxf/panel_mount_right.dxf)   |
| `vfd_slide_plate`      | 1   | 16 ga A1008 steel, black           | 1.52      | 13 x 1.5 x 27           | 27 x 13       | 0     | [STEP](step/vfd_slide_plate.step)     | [DXF](dxf/vfd_slide_plate.dxf)     |
| `baffle`               | 1   | 16 ga 304 stainless                | 1.52      | 290 x 10 x 176          | 290 x 190.7   | 2     | [STEP](step/baffle.step)              | [DXF](dxf/baffle.dxf)              |
| `baffle_shield`        | 1   | 16 ga 304 stainless                | 1.52      | 200 x 1.5 x 150         | 200 x 150     | 0     | [STEP](step/baffle_shield.step)       | [DXF](dxf/baffle_shield.dxf)       |
| `crossbar_front`       | 1   | 16 ga 304 stainless                | 1.52      | 340 x 30 x 13           | 340 x 50.7    | 2     | [STEP](step/crossbar_front.step)      | [DXF](dxf/crossbar_front.dxf)      |
| `crossbar_rear`        | 1   | 16 ga 304 stainless                | 1.52      | 340 x 30 x 13           | 340 x 50.7    | 2     | [STEP](step/crossbar_rear.step)       | [DXF](dxf/crossbar_rear.dxf)       |
| `board_rail_left`      | 1   | 16 ga 304 stainless                | 1.52      | 24.5 x 205 x 24         | 205 x 44.7    | 2     | [STEP](step/board_rail_left.step)     | [DXF](dxf/board_rail_left.dxf)     |
| `board_rail_right`     | 1   | 16 ga 304 stainless                | 1.52      | 24.5 x 205 x 24         | 205 x 44.7    | 2     | [STEP](step/board_rail_right.step)    | [DXF](dxf/board_rail_right.dxf)    |
| `board_stop_1` to `_4` | 4   | 16 ga 304 stainless                | 1.52      | 1.5 x 10 x 22.5         | 22.5 x 10     | 0     | [STEP](step/board_stop_1.step)        | [DXF](dxf/board_stop_1.dxf)        |
| `door_striker`         | 1   | 16 ga 304 stainless                | 1.52      | 48.3 x 82 x 29.9        | 127.6 x 29.9  | 1     | [STEP](step/door_striker.step)        | [DXF](dxf/door_striker.dxf)        |
| `door_switch_bracket`  | 1   | 16 ga A1008 steel, black           | 1.52      | 53 x 52 x 69.2          | 102.3 x 69.2  | 1     | [STEP](step/door_switch_bracket.step) | [DXF](dxf/door_switch_bracket.dxf) |
| `door_switch_barrier`  | 1   | 16 ga A1008 steel, black           | 1.52      | 18 x 56 x 69.2          | 71.3 x 69.2   | 1     | [STEP](step/door_switch_barrier.step) | [DXF](dxf/door_switch_barrier.dxf) |
| `door_switch_cover`    | 1   | 16 ga A1008 steel, black           | 1.52      | 53 x 58.5 x 110.2       | 208.6 x 108.3 | 5     | [STEP](step/door_switch_cover.step)   | [DXF](dxf/door_switch_cover.dxf)   |
| `door_plate`           | 1   | 20 ga 304 stainless, yellow enamel | 0.91      | 128 x 0.9 x 28          | 128 x 28      | 0     | [STEP](step/door_plate.step)          | [DXF](dxf/door_plate.dxf)          |

- The STEP files show each part folded and in its place in the oven.
- The brackets `panel_mount_left` and `panel_mount_right` have M3 clinch nuts 5.0 from an edge. The nut maker needs 4.8. Ask the shop for its own limit.
- `front_panel` has four 90 degree countersinks, 6.72 wide, on its front face. They are on the `COUNTERSINK` layer of the DXF. The four nuts behind them need a 3.9 countersink.
- Weld a 24 x 13.5 bar of the same sheet behind each corner of `front_panel`, in line with the flange. Fill the relief slits. Grind the corners to a 2.85 radius, the same as the outside of the bends.
- Fill the three stud heads of `front_panel` and sand them flush before the powder coat.
- The mounting holes for the boards, the terminal block and the ground bar are not in `bay_tray` yet.

## Renders

| Picture                                            | Shows                                                                                |
|----------------------------------------------------|--------------------------------------------------------------------------------------|
| [front.png](renders/front.png)                     | Front, level with the panel                                                          |
| [three_quarter.png](renders/three_quarter.png)     | Front and right side, with the door switch cover                                     |
| [closeup_panel.png](renders/closeup_panel.png)     | Front panel and warning plate                                                        |
| [closeup_vfd.png](renders/closeup_vfd.png)         | Display                                                                              |
| [door_open.png](renders/door_open.png)             | Board, rails and baffle                                                              |
| [cutaway.png](renders/cutaway.png)                 | Left half of the oven, with the electronics bay below the chamber and airflow arrows |
| [electronics_bay.png](renders/electronics_bay.png) | Electronics bay from above, without the oven body, chamber, ledges and heat shield   |
| [exploded.png](renders/exploded.png)               | Sheet metal parts                                                                    |
| [rear.png](renders/rear.png)                       | Rear panel, power cord, switch and fuses                                             |

The airflow arrows show the intended path in the chamber. Nobody has measured the flow. The renders do not show most of the wiring.

## What is a guess

- **Oven:** sheet and insulation thickness, the height and depth of the space under the chamber, rack heights, the hinge axis, and the size and position of the fan, grille and element.
- **Airflow:** the baffle collar has a 75 cm² hole, but the guessed grille behind it has only 28 cm² open. The fan's flow direction is also a guess.
- **Door switch temperature:** the switches are rated to 80 °C. The air temperature beside the oven is unknown.
- **SSR cooling:** the plate temperature is an estimate, 54 °C at 15 A. The cutoff is 70 °C. A bad seal, weak fans or a tray that does not touch the floor could reach it. See [SSR cooling](SPEC.md#ssr-cooling).
- **Bay seals:** the ledges and foam must keep hot air out of the bay. Nobody has tested them.
- **Contactor:** no stock listing was found for the candidate. It has no auxiliary contact. The circuit that reads its state is not designed.
- **Bought parts:** no part is chosen for the emergency stop, buttons, knob, safety relay, breaker, high-limit thermostat, terminal block, SSR fins or USB socket.
- **Watchdog board:** the circuit is not designed. The model holds a placeholder.

`params.py` tags each value as published, drawing, guess, data sheet or design.

## Measure before you order

1. Space under the chamber: free height and depth, from the control strip to the rear panel. The layout needs 54 and 442. Look for the motor, its duct and the element terminals.
2. Control strip: height, width and sheet thickness. The emergency stop needs 51.4 of height.
3. Door: thickness, hinge axis, the gap to the body, and the free depth behind the lower skin.
4. Chamber: floor height, rack guide height, wire diameter and distance between the uprights.
5. Rear wall: grille diameter and open area, fan wheel, flow direction, and element diameter and depth.
6. Feet: spacing, thread and height.
7. Air temperature beside the right side of the oven during the heating test, where the door switches go.
8. Every bought part, after it arrives.

Then:

1. Put the values in `measured.json`.
2. Run `./make.sh`. Fix the layout if a check fails.
3. Print `artwork/panel_template.pdf` at 100% and lay the real parts on it.
4. Have a qualified person review the mains wiring.
5. Order one set of parts.
