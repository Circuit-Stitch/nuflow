# Enclosure specification

This is the shared contract for the Nuflow enclosure model. Five builder modules follow it: `oven.py`, `bay.py`, `front_panel.py`, `internals.py` and `warning_plate.py`.

The oven is not in hand. Its sizes are published figures, drawing estimates or guesses. The mains wiring design is not reviewed.

| File                           | Contents                                                                                         |
|--------------------------------|--------------------------------------------------------------------------------------------------|
| `params.py`                    | Every size and position, with source tags and layout checks                                      |
| `lib.py`                       | FreeCAD helpers, sheet metal folding, flat patterns and exports                                  |
| `build_all.py`                 | Builds the modules, checks for overlaps and writes `build/`                                      |
| `test_*.py`                    | Tests for `lib.py` and each module                                                               |
| `assembly.py`                  | Builds everything. Writes `nuflow.FCStd`, `step/`, `dxf/` and `meshes/`                          |
| `check.py`                     | Overlaps, clearances, door swing, door switches and flat patterns. Lists the accepted exceptions |
| `template.py`                  | Writes the full-size paper templates in `artwork/`                                               |
| `measure_list.py`              | Lists the values to measure when the oven arrives                                                |
| `color_model.py`               | Colors `nuflow.FCStd`. Runs on purah                                                             |
| `render/`                      | Builds `nuflow.blend` and renders it into `renders/`. Runs on purah                              |
| `make.sh`                      | Runs all of the above. Coloring and rendering need `--color` and `--render`                      |
| `measured.json`                | Optional. Real measurements that replace values in `params.py`                                   |
| `reference/part_dimensions.md` | Sources for the bought parts                                                                     |
| `assets/`                      | Logo artwork and the Jost font, copied from the DOAT project                                     |

```sh
FC=/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
python3 params.py                         # run the layout checks
python3 params.py --measure               # list the oven values to measure
$FC test_lib.py
$FC build_all.py                          # build every module
NUFLOW_MODULES=oven $FC build_all.py      # build one module
./make.sh                                 # everything, with every check
./make.sh --render                        # the same, then every render, on purah
render/render_purah.sh --preview front    # one quick preview
```

## When the oven arrives

1. Run `python3 measure_list.py`. The values that decide the layout come first.
2. Add the measurements to `measured.json`, for example `"STRIP_H": 53.4, "BAY_D": 430`. Keep the display values that are there.
3. Run `python3 params.py`. Fix the layout if a check fails.
4. Run `./make.sh`.

Measure the electronics bay first. It is the space under the chamber, behind the control strip.

1. Unplug the oven. Remove the control strip and the rear panel.
2. Measure the free height from the floor to the lowest part under the chamber (`BAY_H`). The layout needs 54.
3. Measure the free depth on the floor (`BAY_D`). The layout needs 442, which is almost up to the rear panel.
4. Look for the motor, its duct, the element terminals and wires behind the chamber, at Y=335 to 449. The model assumes that none of them comes below Z=92.

If the bay is smaller, the layout does not fit. Change it before you order any part.

Then measure `STRIP_H`, `SKIN_T`, `CHAMBER_Z0`, `FAN_X`, `FAN_Z` and `ELEMENT_D`. Then measure the grille and the fan wheel, because they set the size of the baffle collar.

During the [heating test](../docs/parts.md#heating-test), also log the air temperature beside the oven's right side, at Y=98 to 158 and Z=241 to 314. The door switches go there. They are rated to 80 °C.

Before you order the panel, print `artwork/panel_template.pdf` at 100% and lay the display module on page 1.

Before you drill the door for the warning plate:

1. Open the door skin or look through its vent slots. Find the lower edge of both panes, the springs and the hinge arms.
2. Measure the free depth behind the skin at both rivet holes. Enter it as `DOOR_BAND_D`. The rivets need 5.5 plus 5 spare.
3. Use a drill stop. Do not drill into the space between the panes.

## Axes

- Units are mm.
- X=0 is the oven centerline. +X is right, seen from the front.
- Y=0 is the front face of the control strip and the closed door. +Y points to the rear.
- Z=0 is the bottom of the oven's own feet. +Z points up.

## Layout

| Z range   | Part                                                        |
|-----------|-------------------------------------------------------------|
| 93 to 375 | Door                                                        |
| 78 to 93  | Fixed lip, with the door hinges                             |
| 25 to 74  | Electronics bay, behind the panel and under the heat shield |
| 24 to 78  | Control strip, replaced by the NUFLOW panel                 |
| 0 to 24   | Oven feet and air gap. The oven stands on the bench         |

Mains parts are on the right. Low-voltage parts are on the left. `bay_divider`, a grounded steel wall, separates them from the front panel to the rear.

All electronics are inside the oven's own body. Nothing is below the oven floor except the feet and low screw heads. Only the cord, the switch, the breaker, the fuses, the high-limit reset knob, the USB socket and the thermocouple sockets are at the rear.

There is one exception. The control board is on the left, and one end of it carries 120 VAC for its 5 V supply. `control_board_cover` encloses that end. Its front has a slot for the board only. An insulating sheet covers the tray below. The supply wires stay in `board_mains_sleeve` from the mains side to inside the cover.

Some low-voltage wires must be on the mains side. See [Low-voltage wires on the mains side](#low-voltage-wires-on-the-mains-side).

The model does not show wires, apart from sleeves and the thermocouple leads.

## Decisions

| Conflict                                                                                                          | Choice                                                                                                                                                                                                                                                                        |
|-------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| The display on hand is a U5A. The 182 x 33.5 board with a 138.8 lit area is the W6J.                              | Use the measured U5A sizes in `measured.json`: 212 x 44.2 board, 163 across the characters, 15.5 from the board to the front of the glass. The window is 172 x 19.                                                                                                            |
| The strip is 54 high and the display board is 44.2 high.                                                          | The board sits behind the panel flanges, at Y=20. It would also fit between them, with 1.4 to spare. The title prints in front of the board, above the window.                                                                                                                |
| The hole spacing of the display is good to about 0.5.                                                             | The left stud locates the board. The right stud is on `vfd_slide_plate`, whose slot allows 1.2 each way.                                                                                                                                                                      |
| The display nub is an uneven vacuum seal.                                                                         | Keep `VFD_NUB_CLEAR`, 1.0, free on every side. Nothing may hold or touch the nub.                                                                                                                                                                                             |
| A standard emergency stop ring is 60 across. A 40 head hides the text on a smaller ring.                          | Use a 48 ring and a 30 head. The ring clears the panel edges by 2.1. EMERGENCY and STOP are 3.6 high on a 9 band. From a high or steep angle the head still hides STOP.                                                                                                       |
| 22 mm START and STOP buttons need 43 of depth.                                                                    | Use 16 mm buttons with 18 x 18 heads. They need 30 plus wire room.                                                                                                                                                                                                            |
| The depth behind the strip is unknown.                                                                            | The emergency stop needs 55 with wires. The display needs 45.4 with its adapter and cable room. The divider's cross wall is at 76.5.                                                                                                                                          |
| The panel's flanges would hit the strip box floor, which carries the front feet.                                  | The panel is a shallow pan that sits inside the strip box. It is 52.2 high and its face is flush.                                                                                                                                                                             |
| Corner screws would sit in the bends.                                                                             | The bends stop 24 short of each end, so the metal around the screws is flat. A bar welded behind each corner continues the flange. Fill the slits beside the bends. Grind each corner to the 2.85 outside radius of the bends. The edge then looks the same across the panel. |
| The corner screws must be level with the panel. The M3 head is 1.86 deep and the sheet is 1.52.                   | Use M3 ISO 10642 flat-head socket screws with a 2 mm hex socket. The countersink goes through the sheet, and the nut behind has a 3.9 countersink for the last 0.34.                                                                                                          |
| Emergency stop wiring is 120 VAC. The other panel wiring is low voltage.                                          | The front wall of `bay_divider` separates them.                                                                                                                                                                                                                               |
| The chamber is close to the electronics.                                                                          | `heat_shield` covers the whole tray. It has 18 of air above it.                                                                                                                                                                                                               |
| Hot air fills the space beside and above the shield.                                                              | Three ledges on the oven body and foam strips close the space around the shield. See [Airflow](#airflow).                                                                                                                                                                     |
| The emergency stop's terminals carry 120 VAC, and grounded metal is 0.8 to 2.0 away.                              | `estop_liner`, an insulating box, encloses the contact blocks, their terminals and the wires behind them.                                                                                                                                                                     |
| The strip opening is 53.2 high, and the bay has no other large opening.                                           | The tray, divider, legs, shield and electronics are one unit, 51.6 high. Assemble it on the bench, then slide it in.                                                                                                                                                          |
| Free space beside the chamber is about 33 wide and hot.                                                           | The door switches go outside the right wall, on their own bracket. A striker on the door edge presses them.                                                                                                                                                                   |
| Hot air leaves the gap between the door and the body, and the door's side vents. The switches are rated to 80 °C. | The switch bracket is 55 behind the gap. The striker has an 82 leg that covers the gap beside the switches. Nobody has measured the air there. If it is above 65 °C, increase `DS_SETBACK` or add a deflector.                                                                |
| Door switch 2 is low voltage but sits on the mains side.                                                          | Its sleeve runs down inside the oven's right side, ahead of the mains sleeve. It passes behind the emergency stop and through a grommet in the divider.                                                                                                                       |
| The SSR must be inside the body, without a heatsink outside.                                                      | It lies on `ssr_plate`, a 150 x 210 x 6 aluminum plate with thermal grease on the bare steel tray. Two finned blocks stand on the plate in the fans' air. See [SSR cooling](#ssr-cooling).                                                                                    |
| The bay has 46.8 of height for the contactor.                                                                     | Use the Finder 66.82.8.120.4300. It is 33.5 high when it lies on the divider. See [Open points](#open-points).                                                                                                                                                                |
| The original rear openings are in the way of the new fittings.                                                    | Keep the oven's rear panel. `rear_adapter_mains` and `rear_adapter_lv` lie on it and cover the original openings.                                                                                                                                                             |
| The rear fittings are lower than the floor's rear lip.                                                            | Trim the lip to Z=35 at `LIP_NOTCHES`.                                                                                                                                                                                                                                        |
| The electronics must come out for service.                                                                        | The unit slides out to the front. The rear panel comes away with its fittings. See [Service](#service).                                                                                                                                                                       |
| Both fan intake and fan outlet pass through the rear grille.                                                      | The baffle has a center intake with a collar, open edges for the outlet, and a second shield ahead of the intake.                                                                                                                                                             |

If the strip is under 51.4 high, the 46.5 emergency stop body no longer fits.

## Electronics bay

Seen from above, `bay_divider` has three walls. The front wall stands beside the emergency stop. The cross wall is behind the emergency stop and the buttons. The long wall runs to the rear at X=-50.

| Zone        | Position                   | Contents                                                                                                      |
|-------------|----------------------------|---------------------------------------------------------------------------------------------------------------|
| Front       | Y=0 to 76, across the oven | Display, encoder and buttons, left of X=151. Emergency stop on the right                                      |
| Low voltage | X=-190 to -50              | Control board, watchdog board, boost converter, level shifter, USB isolator, thermocouple reader and two fans |
| Mains       | X=-48 to 190, behind Y=78  | Safety relay, contactor, terminal block, ground bar, SSR plate and the rear fittings                          |

### Airflow

1. Air enters through 30 slots in the tray, over a window in the oven floor below the display. The slots have 15.5 cm² of open area.
2. It passes the display electronics and the low-voltage boards.
3. Two 40 mm fans blow it through the divider, across the SSR plate and its fins.
4. It leaves through 22 slots in the oven's right side, at Y=203 to 337 and Z=34 to 70. They have 17.7 cm².

The space beside and above the heat shield is hot. The bay must not draw air from it, and the fans must not blow air back to their own inlet.

| Joint                                                       | Closed by                                                     |
|-------------------------------------------------------------|---------------------------------------------------------------|
| Heat shield to the oven's sides                             | `bay_ledge_left` and `bay_ledge_right`, with foam under each  |
| Heat shield to the oven's lip                               | `bay_ledge_front`, with foam under it                         |
| Heat shield to the rear panel                               | Foam strip on the shield. The rear panel presses on it        |
| Shield notch                                                | Foam around the capillary, the heater wires and the fan wires |
| Divider to the panel, the lip, the floor and the rear panel | Foam strips                                                   |
| Bend relief slits of the divider                            | Silicone                                                      |
| Sleeves and leads                                           | Grommets, and a split plug around the thermocouple leads      |

- The ledges stay in the oven. The unit slides under them. The foam bends as the shield's screw heads pass.
- `check.py` fills the free space on a 3 mm grid. It fails if the low-voltage side, the mains side or the hot space join anywhere except at the fans. It may miss an opening that is smaller than 3 mm in one direction.
- The foam seals only when it touches. Before the first hot run, close the oven, run the fans, and hold a smoke source at the gaps around the control strip and the rear panel. Smoke must enter only at the intake slots.
- The ledges also stop air between the bay and the space around the chamber. Look for vents in the original floor or sides that cooled that space. If there are any, keep them open above the ledges.
- The slots are 2.4 wide, so a 2.5 mm probe does not pass. The tray and the grille plate hold the slots.
- The exhaust is 45 behind and 171 below the door switch cover. The intake is under the front left of the oven.
- Wire guards cover the fan holes on the mains side.
- The fans are Noctua NF-A4x20 5V, 0.1 A each at most. They run from the control board's 5 V supply. That supply is ahead of the contactor, so the fans keep running after a trip.
- The 5 V loads add up to 1.14 A. The supply gives 2 A. The logic current of 0.2 A in that sum is a guess.

### SSR cooling

The SSR makes about 1.2 W per amp. These temperatures are estimates from `ssr_plate()` in `params.py`. Nobody has measured them.

| Current | Heat   | Plate, expected case | Plate, worse case |
|---------|--------|----------------------|-------------------|
| 12 A    | 14.4 W | 50 °C                | 72 °C             |
| 15 A    | 18.0 W | 54 °C                | 78 °C             |

| Assumption                                             | Expected case | Worse case |
|--------------------------------------------------------|---------------|------------|
| Room air                                               | 25 °C         | 30 °C      |
| Fan flow, compared with free air                       | 50%           | 35%        |
| Intake air that leaks in from the hot space, at 100 °C | 0%            | 5%         |
| Tray touches the oven floor                            | Yes           | No         |
| Air over the plate at 15 A                             | 37 °C         | 51 °C      |
| Air at the exhaust at 15 A                             | 43 °C         | 60 °C      |

- Both cases include about 32 W that passes from the chamber into the bay through the insulation and the shield. That value is an estimate.
- Each finned block is 135 x 50 x 25. The two blocks give about 40% of the plate's cooling in the expected case.
- The SSR base is about 6 to 8 °C hotter than the plate. The data sheet's derating curves imply a limit of about 109 °C at the base.
- `thermostat_70c` is on the plate. It opens the contactor at 70 °C without the firmware. A run does not reach it in the expected case.
- Do not raise the 70 °C point to avoid trips. Check the foam, the thermal grease, the tray screws and the fans first.
- Log the plate temperature in the heating test.

### Electronics thermostat reset

`thermostat_70c` resets itself. It opens at 70 °C and closes at about 55 °C. It is under the heat shield, where nobody can reach a reset button.

The heat must not start again when it closes:

1. The contactor opens. `contactor_sense` reports it on PC15.
2. The firmware latches a fault, stops the watchdog pulses and turns the SSR off.
3. The safety relay opens, so the contactor stays open after the thermostat closes.
4. Only a person at the front panel can clear the fault. A new run needs START.

- If the firmware has crashed, the watchdog has already opened the safety relay.
- Test this before the first hot run. Open the thermostat circuit during a run with the lamp load, then close it. The lamp must stay off.
- The candidate is Honeywell 2455R 82-195 L70C: normally closed, automatic reset, 15 A at 240 VAC. A distributor lists its limits. Confirm its bracket, terminals and tolerance in the data sheet.
- This fault depends on `contactor_sense`, which is not designed.

### Low-voltage wires on the mains side

These wires are exceptions to the rule that mains and low voltage stay on their own sides.

| Wires                                     | Part              | Route                                                                                                        | Closest mains part                              |
|-------------------------------------------|-------------------|--------------------------------------------------------------------------------------------------------------|-------------------------------------------------|
| Door switch 2, PC14                       | `door_lead_lv`    | From the switch cover, down beside the insulation, behind the emergency stop and through the front wall      | Mains door sleeve, 11.0 away                    |
| Relay coil, SSR input and contactor state | `control_lead_lv` | Through the long wall at Y=187, then above the front fins to the SSR, and down to the relay and the detector | Sleeve of the control board's supply, 10.2 away |

- Put the wires in a second sleeve over their own insulation. The sleeve must be rated for at least 600 V and 200 °C.
- Tie each sleeve to grounded metal at least every 100 mm, and beside every bend. A loose wire end must not reach a mains terminal.
- Keep 10 mm to every mains terminal and mains sleeve. `check.py` measures this. The sleeves end at the relay, the SSR and the detector, which carry mains on their other side.
- The relay, the SSR and the detector must have reinforced insulation between the two sides. Confirm this in each data sheet.
- PC14 is not isolated from the logic. A fault between this wire and mains would put mains on the control board.

### Emergency stop insulation

- `estop_liner` is a box of 0.43 polypropylene sheet, UL 94 V-0. It slides over the contact blocks from the rear.
- Its rear part is a hood that reaches 10 past the terminals. It covers the wires where they leave the blocks.
- The liner is 0.3 above the front right foot bolt. If the real bolt head is higher than 2.75, fit a low-head bolt.
- `shield_front_trim` covers the bare edge of the heat shield above the wires.
- Choose contact blocks with recessed, finger-safe terminals.

### Open points

- **Contactor:** the Finder 66.82.8.120.4300 has two 30 A normally open poles with AgSnO2 contacts and a 120 VAC coil. It has no auxiliary contact and no mechanically linked contact. One pole switches the heater circuit. The second pole gives the contactor's state.
- **Contactor ordering code:** the first digit of the last group is the contact material. 4 is AgSnO2 and 1 is AgNi. 0 is AgCdO, which the data sheet allows only for ATEX versions, so do not order the 66.82.8.120.0300.
- **Contactor gap:** the data sheet gives only micro-disconnection between open contacts. The version with a gap of 1.5 mm or more has a DC coil only. The contactor is not an isolator. Unplug the oven before service.
- **Contactor stock:** no stock listing was found for the 4300. A distributor still lists the 0300. Ask a Finder distributor.
- **Contactor state:** the insulation between the two poles is basic insulation only. The second pole must not switch 3.3 V. It switches 120 VAC to `contactor_sense`, which must give an isolated signal. That circuit is not designed.
- **Fans:** the 70 °C limit is published for the PWM model only.
- **SSR fins, USB socket, terminal block and high-limit thermostat:** no part is chosen.

## Builder interface

Each module defines `build()`. It takes no arguments and returns a list of dicts from `lib.part()` or `lib.sheet_part()`.

| Key        | Value                                                      |
|------------|------------------------------------------------------------|
| `name`     | Exact name from the tables below                           |
| `group`    | Group from the tables below                                |
| `shape`    | FreeCAD shape in world position, door closed               |
| `material` | Key of `params.MATERIALS`                                  |
| `kind`     | `sheet_metal`, `bought`, `oven` or `print`                 |
| `flat`     | Flat pattern for `sheet_metal`. `None` for the other kinds |
| `asset`    | Optional. Model file that replaces the shape in the render |
| `matrix`   | Optional. 4 x 4 list that places the asset, in mm          |
| `note`     | Optional. Short remark                                     |

`print` means ink artwork. It does not mean 3D printing.

Rules:

- Take every shared size from `params.py`. Add a missing shared size there, not in a module.
- Sizes that only shape one part, such as a fillet, may stay in the module.
- Give each material its own part. Split a button into body, bezel and cap.
- A part may be a compound, except a sheet metal part. A sheet metal part is one solid.
- Parts may touch. They may not overlap. List true exceptions, such as a screw in its thread, in `OVERLAP_OK`.
- The module that owns a sheet cuts every hole in it, including holes for other modules' parts.
- The module that owns the outer part makes the screws.
- Do not run code at import. `build_all.py` runs the module.

`build_all.py` writes `build/<module>/` with `step/`, `stl/`, `dxf/` and `manifest.json`. These files are for work on one module. The renderer uses `meshes/scene.json` and the STL files beside it. STL files are in mm and already in place. `look` in the manifest names the appearance.

### Sheet metal

`lib.Sheet` builds the folded part and its flat pattern together. All sizes are outside sizes. The sheet lies on the side of the plate that `u x v` points to. `up=True` bends a flange toward that side.

| Part          | origin              | u         | v         | Flanges                                                         |
|---------------|---------------------|-----------|-----------|-----------------------------------------------------------------|
| `front_panel` | `(0, PANEL_Y1, 0)`  | (1, 0, 0) | (0, 0, 1) | N and S, `up=False`                                             |
| `bay_divider` | `(0, DIVIDER_Y, 0)` | (1, 0, 0) | (0, 0, 1) | E `up=True` and W `up=False`. Each carries feet and top flanges |

`test_lib.py` has small examples. One edge can hold more than one flange when each flange has a `span`.

- A cut that enters a bend stops the build.
- A cut closer than 10 mm to the outside of a bend gives a warning. The build reports it as a problem.
- Bends are 90 degrees only.
- DXF layers are `CUT`, `BEND_UP`, `BEND_DOWN` and `COUNTERSINK`. A circle on `COUNTERSINK` is the outer edge of a 90 degree countersink, on the face that the pattern shows.

## Parts: oven.py

Prefix the constants with `P.` in code.

| Name                 | Group   | Material            | Kind   | Geometry                                                                                                                                                                                         |
|----------------------|---------|---------------------|--------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `oven_skin`          | body    | `stainless_brushed` | oven   | Top and sides, `SKIN_T` thick, from `BODY_FRONT_Y` to the rear. The sides continue forward beside the strip. `LEDGE_RIVETS` on both sides. `EXHAUST_WINDOW` and the door lead holes on the right |
| `oven_floor`         | body    | `stainless_brushed` | oven   | Bottom pan at `BODY_Z0`. It runs forward to Y=0 and carries the front feet. `INTAKE_WINDOW`, `TRAY_SCREWS` holes. The rear lip is trimmed at `LIP_NOTCHES`                                       |
| `oven_front_frame`   | body    | `stainless_brushed` | oven   | Face at `BODY_FRONT_Y`, above the lip, around the chamber mouth. Rivet nut holes at `DOOR_STOPS`                                                                                                 |
| `oven_lip`           | body    | `stainless_brushed` | oven   | Hollow lip, `LIP_Z0` to `LIP_Z1`, Y=0 to `BODY_FRONT_Y`                                                                                                                                          |
| `oven_rear_panel`    | body    | `aluminized`        | oven   | The original rear panel with `REAR_MOTOR_VENT` and `REAR_TOP_VENT`. New openings for the fittings, from `REAR_CUTS` and `ADAPTERS`                                                               |
| `oven_rear_bumpers`  | body    | `stainless_brushed` | oven   | Two, from `REAR_BUMPER`                                                                                                                                                                          |
| `oven_feet`          | body    | `rubber_black`      | oven   | Four tapered feet at `OVEN_FEET`                                                                                                                                                                 |
| `chamber_liner`      | chamber | `aluminized`        | oven   | Floor, ceiling and sides. Open at the front. Holes at `TC_PORT` and `TC_CLIP_RIVET`                                                                                                              |
| `chamber_rear_wall`  | chamber | `aluminized`        | oven   | Wall at `CHAMBER_Y1` with the slotted fan grille, `BULB_PORT`, `BULB_CLIP_RIVETS` and baffle standoff holes                                                                                      |
| `chamber_insulation` | chamber | `insulation`        | oven   | `INSUL_T` outside the liner's top, floor and sides. Holes at the ports                                                                                                                           |
| `rack_guides`        | chamber | `stainless_rod`     | oven   | Wire guides on both sides at `RACK_Z`. `RACK_Z` is the top of the wire                                                                                                                           |
| `fan_wheel`          | chamber | `aluminized`        | oven   | Behind the grille, inside the element ring                                                                                                                                                       |
| `fan_motor`          | chamber | `zinc_steel`        | oven   | Behind the fan                                                                                                                                                                                   |
| `heating_element`    | chamber | `element_sheath`    | oven   | `ELEMENT_TURNS` rings at `ELEMENT_YS`                                                                                                                                                            |
| `door_shell`         | door    | `stainless_brushed` | oven   | Hollow door with the window opening and vent slots on top and sides                                                                                                                              |
| `door_window_border` | door    | `silicone_black`    | oven   | Black frame between `WINDOW_*` and `GLASS_*`                                                                                                                                                     |
| `door_glass_outer`   | door    | `glass_clear`       | oven   | Outer pane                                                                                                                                                                                       |
| `door_glass_inner`   | door    | `glass_clear`       | oven   | Inner pane                                                                                                                                                                                       |
| `door_gasket`        | body    | `silicone_black`    | oven   | Fills the space from the door to `BODY_FRONT_Y`, around the chamber mouth. It stays on the body when the door opens                                                                              |
| `door_handle`        | door    | `stainless_brushed` | oven   | Full-width bow. The concept image shows a straight bar. Follow the real oven's bow                                                                                                               |
| `door_hinges`        | door    | `stainless_rod`     | oven   | Two small hinge plates at the lip                                                                                                                                                                |
| `door_glass_spacer`  | door    | `aluminized`        | oven   | Channel between the panes                                                                                                                                                                        |
| `fan_housing`        | chamber | `aluminized`        | oven   | Closes the space around the fan and element. A guess                                                                                                                                             |
| `chamber_screws`     | chamber | `stainless_rod`     | oven   | Heads only                                                                                                                                                                                       |
| `oven_screws`        | body    | `stainless_rod`     | oven   | Heads only                                                                                                                                                                                       |
| `oven_foot_bolts`    | body    | `zinc_steel`        | bought | Four short M5 bolts that hold the feet. A guess. The heads must be low, because the tray passes between them                                                                                     |
| `panel_mount_screws` | body    | `stainless_rod`     | bought | Four M3 button head screws through the oven sides into the panel brackets                                                                                                                        |

## Parts: bay.py

| Name                                                     | Group | Material                         | Kind        | Geometry                                                                                                         |
|----------------------------------------------------------|-------|----------------------------------|-------------|------------------------------------------------------------------------------------------------------------------|
| `bay_tray`                                               | bay   | `crs_16ga`                       | sheet_metal | Flat plate on the oven floor, `TRAY_X1`, `TRAY_Y`. `INTAKE` slots and holes for flush studs and clinch nuts      |
| `bay_divider`                                            | bay   | `crs_16ga`                       | sheet_metal | One sheet with three walls. Feet, top flanges, two fan holes and `DIVIDER_GROMMETS`                              |
| `shield_leg_1` to `shield_leg_4`                         | bay   | `crs_16ga`                       | sheet_metal | C sections at `SHIELD_LEGS`. They hold the corners of the heat shield                                            |
| `heat_shield`                                            | bay   | `ss304_20ga`                     | sheet_metal | Top at `HEAT_SHIELD_Z`. Side flanges bent down. `SHIELD_NOTCH` at the rear                                       |
| `exhaust_grille`                                         | bay   | `crs_16ga`                       | sheet_metal | `EXHAUST` slots. Inside the right skin. Grounded                                                                 |
| `rear_adapter_mains`                                     | bay   | `crs_16ga`                       | sheet_metal | On the oven's rear panel, right. Cord, main switch and breaker. Grounded                                         |
| `rear_adapter_lv`                                        | bay   | `crs_16ga`                       | sheet_metal | On the oven's rear panel, left. Thermocouple slot and USB socket. It covers the original cord openings. Grounded |
| `bay_ledge_left`, `bay_ledge_right`                      | bay   | `crs_16ga`                       | sheet_metal | L sections on the oven's sides, at `LEDGE_Z`. Holes for the leads that run down into the bay                     |
| `bay_ledge_front`                                        | bay   | `crs_16ga`                       | sheet_metal | L section behind the lip. It is riveted to the side ledges                                                       |
| `bay_seals`                                              | bay   | `silicone_black`                 | bought      | Closed-cell silicone foam strips, drawn at their fitted size, and silicone in the divider's relief slits         |
| `tray_studs`                                             | bay   | `zinc_steel`                     | bought      | M4 flush studs at `WALL_STUDS` and `SSR_PLATE_STUDS`, and the M5 main ground stud at `MAIN_GROUND`               |
| `tray_screws`, `tray_nuts`                               | bay   | `zinc_steel`                     | bought      | Six M4 button heads up through the oven floor, into clinch nuts in the tray                                      |
| `heat_shield_screws`                                     | bay   | `stainless_rod`                  | bought      | Seven M4 screws at `SHIELD_SCREWS`                                                                               |
| `divider_screws`                                         | bay   | `zinc_steel`                     | bought      | They hold the contactor, the DIN rail and the fans                                                               |
| `fan_guards`                                             | bay   | `zinc_steel`                     | bought      | Two wire guards on the mains side                                                                                |
| `divider_trim`, `shield_notch_trim`, `shield_front_trim` | bay   | `rubber_black`, `silicone_black` | bought      | Edge trims                                                                                                       |
| `bay_grommets`, `door_lead_grommets`, `ledge_grommets`   | bay   | `silicone_black`                 | bought      | In the divider, in the oven's side and the switch barrier, and in the side ledges                                |
| `grille_rivets`, `ledge_rivets`, `adapter_screws`        | bay   | `stainless_rod`, `zinc_steel`    | bought      | 1/8 inch blind rivets, and M3 screws into rivet nuts                                                             |

## Parts: front_panel.py

| Name                  | Group    | Material         | Kind        | Geometry                                                                                                                                                                     |
|-----------------------|----------|------------------|-------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `front_panel`         | panel    | `crs_16ga_cream` | sheet_metal | Pan with top and bottom flanges. Window, encoder, two button and emergency stop holes, three stud holes. The front edge of the four corners is ground to `PANEL_EDGE_R`      |
| `panel_mount_left`    | panel    | `crs_16ga`       | sheet_metal | L bracket inside the strip box. `PANEL_MOUNT_*`. M3 clinch nuts behind the corner screws, 5.0 from its edge. The nut maker needs 4.8. It fits between the welded corner bars |
| `panel_mount_right`   | panel    | `crs_16ga`       | sheet_metal | Mirror image                                                                                                                                                                 |
| `panel_screws`        | panel    | `stainless_rod`  | bought      | Four M3 x 8 ISO 10642 screws at `PANEL_SCREWS`. The heads are level with the face and have a 2 mm hex socket                                                                 |
| `panel_mount_nuts`    | panel    | `zinc_steel`     | bought      | Eight M3 clinch nuts. The four at the panel have a small countersink, `PANEL_NUT_CSK_D`                                                                                      |
| `panel_relief_fill`   | panel    | `crs_16ga_cream` | bought      | Four 24 x 13.5 bars of 16 ga steel, welded behind the corners, and weld in the four relief slits                                                                             |
| `panel_stud_heads`    | panel    | `crs_16ga_cream` | bought      | Flush heads of the three panel studs. Fill and sand over them before the powder coat                                                                                         |
| `panel_ground_stud`   | panel    | `zinc_steel`     | bought      | M4 flush stud at `GROUND_STUD`, between the divider and the emergency stop. The nut has 6.9 of free space on each side                                                       |
| `vfd_lens`            | display  | `lens_smoke`     | bought      | `LENS`, behind the window                                                                                                                                                    |
| `vfd_glass`           | display  | `glass_vfd`      | bought      | `VFD_GLASS` tube, `VFD_TUBE_T` thick, front at `VFD_TUBE_Y`. `VFD_NUB` hangs below it, with its center `VFD_NUB_Y` behind the front of the glass                             |
| `vfd_board`           | display  | `pcb_green`      | bought      | `VFD_BOARD`, front at `VFD_BOARD_Y`, two holes at `VFD_HOLES`                                                                                                                |
| `vfd_rear_parts`      | display  | `plastic_black`  | bought      | Transformer T2 (`VFD_T2_*`), capacitor C19 (`VFD_C19_*`), CN1 pins and simple blocks for the lower parts. `VFD_REAR` is the taller of T2 and C19                             |
| `vfd_standoffs`       | display  | `zinc_steel`     | bought      | M3 studs, spacers and nuts. The left spacer is `VFD_STANDOFF_L` long. The right one is shorter by the slide plate                                                            |
| `vfd_slide_plate`     | display  | `crs_16ga`       | sheet_metal | Plate behind the panel that carries the right stud. `VFD_SLOT` lets it slide along X. The panel stud at `VFD_SLIDE_STUD` clamps it                                           |
| `vfd_pad`             | display  | `rubber_black`   | bought      | Two strips between the panel and the board's lower edge. They miss CN1 and the nub, and stop the board from rotating                                                         |
| `vfd_adapter`         | display  | `pcb_green`      | bought      | `ADAPTER` at `ADAPTER_X`, `ADAPTER_Y`. Its header is centered at `ADAPTER_PIN_Z`. Asset `vendor/vfd_adapter_v4.step`                                                         |
| `encoder`             | controls | `pcb_green`      | bought      | Board at `ENC_BOARD_Y`, from `vendor/adafruit_4991_encoder.step`. The STEP shaft is too long, so `encoder_shaft` replaces it                                                 |
| `encoder_shaft`       | controls | `zinc_steel`     | bought      | Body, bushing, nut and shaft                                                                                                                                                 |
| `knob_grip`           | controls | `plastic_black`  | bought      | Knurled `KNOB`, front at `KNOB_Y0`                                                                                                                                           |
| `knob_cap`            | controls | `aluminum`       | bought      | Turned metal face with a pointer line                                                                                                                                        |
| `start_bezel`         | controls | `plastic_black`  | bought      | `BTN_HEAD` frame and the body behind the panel                                                                                                                               |
| `start_cap`           | controls | `plastic_green`  | bought      | `BTN_CAP`                                                                                                                                                                    |
| `stop_bezel`          | controls | `plastic_black`  | bought      | As START                                                                                                                                                                     |
| `stop_cap`            | controls | `plastic_red`    | bought      | `BTN_CAP`                                                                                                                                                                    |
| `estop_ring`          | estop    | `plastic_yellow` | bought      | `ESTOP_RING` on the panel face                                                                                                                                               |
| `estop_head`          | estop    | `plastic_red`    | bought      | Mushroom head, `ESTOP_HEAD`                                                                                                                                                  |
| `estop_neck`          | estop    | `plastic_black`  | bought      | Collar between the ring and the head                                                                                                                                         |
| `estop_body`          | estop    | `plastic_black`  | bought      | `ESTOP_BODY`, behind the panel                                                                                                                                               |
| `estop_liner`         | estop    | `plastic_white`  | bought      | Insulating box and hood, `ESTOP_LINER_*`, around the contact blocks                                                                                                          |
| `print_logo`          | artwork  | `ink_black`      | print       | `lib.artwork(LOGO_JSON, LOGO_H, LOGO_X, LOGO_Z, 0)`                                                                                                                          |
| one per `PRINT_TEXT`  | artwork  | `ink_black`      | print       | `print_title`, `print_subtitle`, `print_select`, `print_start` and `print_stop`                                                                                              |
| `print_lines`         | artwork  | `ink_black`      | print       | `PRINT_LINES`: x, z0, z1, width                                                                                                                                              |
| `print_stripe_red`    | artwork  | `ink_red`        | print       | `STRIPES[0]` across `STRIPE_X`                                                                                                                                               |
| `print_stripe_orange` | artwork  | `ink_orange`     | print       | `STRIPES[1]`                                                                                                                                                                 |
| `print_stripe_yellow` | artwork  | `ink_yellow`     | print       | `STRIPES[2]`                                                                                                                                                                 |
| `print_estop`         | artwork  | `ink_black`      | print       | `RING_TEXT` on the front of the yellow ring                                                                                                                                  |

The logo is exactly 25 mm tall. Do not change it.

`assembly.py` copies `DISPLAY_TEXT`, `VFD_CHAR`, `VFD_CHAR_PITCH` and `VFD_ROW_PITCH` into `meshes/scene.json`. The renderer draws the lit characters from that file, centered at `VFD_X`, `VFD_Z`. `DISPLAY_TEXT` is the REFLOW production screen in `docs/firmware.md`. The model has no lit characters.

## Parts: internals.py

| Name                             | Group       | Material        | Kind        | Geometry                                                                                                                                 |
|----------------------------------|-------------|-----------------|-------------|------------------------------------------------------------------------------------------------------------------------------------------|
| `baffle`                         | chamber     | `ss304_16ga`    | sheet_metal | `BAFFLE_W` x `BAFFLE_H` with the intake hole. Short top and bottom flanges toward the door                                               |
| `baffle_shield`                  | chamber     | `ss304_16ga`    | sheet_metal | Flat plate, `BAFFLE_SHIELD`, ahead of the intake                                                                                         |
| `baffle_collar`                  | chamber     | `stainless_rod` | bought      | Tube, `BAFFLE_COLLAR`, from the baffle toward the grille                                                                                 |
| `baffle_standoffs`               | chamber     | `stainless_rod` | bought      | At `BAFFLE_STANDOFFS` and `SHIELD_STANDOFFS`, with screws                                                                                |
| `crossbar_front`                 | chamber     | `ss304_16ga`    | sheet_metal | Channel, legs down, at `CROSSBAR_Y[0]`. One adjustment slot per side, `RAIL_SLOT_X`. `CROSSBAR_NOTCH` at each end sits on the guide wire |
| `crossbar_rear`                  | chamber     | `ss304_16ga`    | sheet_metal | The same at `CROSSBAR_Y[1]`                                                                                                              |
| `board_rail_left`                | chamber     | `ss304_16ga`    | sheet_metal | Z section, `RAIL_L` long. Foot outward, ledge inward, ledge top at `BOARD_Z0`                                                            |
| `board_rail_right`               | chamber     | `ss304_16ga`    | sheet_metal | Mirror image                                                                                                                             |
| `board_stop_1` to `board_stop_4` | chamber     | `ss304_16ga`    | sheet_metal | Small stops that rise past the ledge, so the board cannot slide off                                                                      |
| `rail_screws`                    | chamber     | `stainless_rod` | bought      | Four M4 at `RAIL_FOOT_SCREW_X`. Tapped plates under the crossbars cannot turn between the legs                                           |
| `frame_collars`                  | chamber     | `stainless_rod` | bought      | Four 5 mm shaft collars on the lowest guide wires, at `FRAME_COLLAR_Y`. They locate the rear crossbar                                    |
| `sample_board`                   | chamber     | `pcb_green`     | bought      | `SHOW` board, underside at `BOARD_Z0`, centered at X=0, `BOARD_YC`. Asset: its GLB                                                       |
| `air_thermocouple`               | chamber     | `fiberglass`    | bought      | Bead at `AIR_TC`, lead out through `TC_PORT`                                                                                             |
| `check_thermocouple`             | chamber     | `fiberglass`    | bought      | Bead at `CHECK_TC`, lead out through `TC_PORT`                                                                                           |
| `thermocouple_clip`              | chamber     | `stainless_rod` | bought      | Holds both leads. It does not touch a bead                                                                                               |
| `high_limit_bulb`                | chamber     | `stainless_rod` | bought      | `BULB` along X at `BULB_POS`, with its clips                                                                                             |
| `clip_rivets`                    | chamber     | `stainless_rod` | bought      | Three blind rivets, at `BULB_CLIP_RIVETS` and `TC_CLIP_RIVET`                                                                            |
| `high_limit_capillary`           | chamber     | `stainless_rod` | bought      | From the bulb through `BULB_PORT`, down behind the chamber and through the shield's notch to the body. Coil the slack behind the chamber |
| `door_striker`                   | door_switch | `ss304_16ga`    | sheet_metal | L on the door's right edge. The leg reaches 60 behind the door. The wing's rear face is at `STRIKER_Y`                                   |
| `door_striker_washers`           | door_switch | `stainless_rod` | bought      | `STRIKER_GAP` thick. They keep the leg off the side of the body                                                                          |
| `door_switch_bracket`            | door_switch | `crs_16ga`      | sheet_metal | L. The plate at `DS_PLATE_Y0` has two 12.5 holes. The leg screws to the oven side                                                        |
| `door_switch_cover`              | door_switch | `crs_16ga`      | sheet_metal | Outer side, top, bottom and rear. `DS_COVER_*`. It covers the holes in the oven's side                                                   |
| `door_switch_barrier`            | door_switch | `crs_16ga`      | sheet_metal | Grounded wall at `DS_BARRIER_X` between the switches                                                                                     |
| `door_switch_mains`              | door_switch | `plastic_black` | bought      | Z-15GQ-B at `DS_X[0]`, plunger at `DS_Z`, long end down                                                                                  |
| `door_switch_lv`                 | door_switch | `plastic_black` | bought      | Z-15GQ-B at `DS_X[1]`                                                                                                                    |
| `door_switch_metal`              | door_switch | `zinc_steel`    | bought      | Threads, nuts and plungers of both switches. Plunger tips touch the striker                                                              |
| `door_stops`                     | door_switch | `stainless_rod` | bought      | Two at `DOOR_STOPS`, with a counterbore for the screw                                                                                    |
| `door_stop_screws`               | door_switch | `stainless_rod` | bought      | M4, into rivet nuts in `oven_front_frame`                                                                                                |
| `door_striker_screws`            | door_switch | `stainless_rod` | bought      | M4 at `STRIKER_SCREWS`, into rivet nuts. They move with the door                                                                         |
| `door_switch_screws`             | door_switch | `zinc_steel`    | bought      | Screws of the bracket, barrier and cover                                                                                                 |
| `door_lead_mains`                | door_switch | `cable_black`   | bought      | Heat-rated sleeve. From the switch cover through the oven's side, to the rear, down beside the insulation and through the right ledge    |
| `door_lead_lv`                   | door_switch | `cable_black`   | bought      | The same with a second sleeve, 36 ahead of the mains sleeve, then behind the emergency stop and through the divider                      |
| one per `BAY_ITEMS`              | electronics | see below       | bought      | At `pos` and within `size`. Use the dict keys as names                                                                                   |
| `board_pads`                     | electronics | `rubber_black`  | bought      | Under the small boards                                                                                                                   |
| `ssr_plate_screws`               | electronics | `zinc_steel`    | bought      | Screws of the SSR, the thermostat and the finned blocks, into tapped holes in the plate                                                  |
| `control_lead_lv`                | electronics | `cable_black`   | bought      | Low-voltage sleeve on the mains side, with three branches                                                                                |
| `din_rail`                       | electronics | `zinc_steel`    | bought      | 36 long, upright on the divider, behind `safety_relay`                                                                                   |
| `board_standoffs`                | electronics | `zinc_steel`    | bought      | Under the low-voltage end of the control board, and under the watchdog board, reader and isolator                                        |
| `control_board_standoffs_mains`  | electronics | `plastic_white` | bought      | Two nylon posts under the 120 VAC end of the control board                                                                               |
| `control_board_cover`            | electronics | `plastic_black` | bought      | Closed insulating cover over the 120 VAC end of the control board                                                                        |
| `control_board_insulator`        | electronics | `plastic_white` | bought      | Insulating sheet on the tray under that end                                                                                              |
| `board_mains_sleeve`             | electronics | `cable_black`   | bought      | Sleeve with its wires, through the grommet `board_mains` into the cover. Fill its ends with silicone                                     |
| `cord_strain_relief`             | electronics | `plastic_black` | bought      | At rear cut `cord`                                                                                                                       |
| `power_cord`                     | electronics | `cable_black`   | bought      | Short length behind the oven, down to the bench                                                                                          |
| `main_switch`                    | electronics | `plastic_black` | bought      | At rear cut `main_switch`                                                                                                                |
| `main_breaker`                   | electronics | `plastic_black` | bought      | At rear cut `breaker`                                                                                                                    |
| `fuse_control`, `fuse_fan`       | electronics | `plastic_black` | bought      | At the rear cuts with the same names                                                                                                     |
| `high_limit_thermostat`          | electronics | `zinc_steel`    | bought      | On its side at rear cut `high_limit_reset`. The reset knob is outside                                                                    |
| `usb_jack`                       | electronics | `zinc_steel`    | bought      | Panel socket at rear cut `usb`, on a short cable to the isolator                                                                         |

Materials for `BAY_ITEMS`: `aluminum` for `ssr_plate` and the fins, `plastic_black` for `ssr`, `mains_terminal_block` and the fans, `plastic_white` for `contactor`, `contactor_sense` and `safety_relay`, `zinc_steel` for `ground_bar` and `thermostat_70c`, and `pcb_green` for the boards. `tc_reader` uses the asset `vendor/tc_reader.step`. `control_board` uses `vendor/gaggiaboard_v3.stl`.

`vendor` GLB files are in meters with Y up. The `matrix` for a GLB must include the scale of 1000.

## Parts: warning_plate.py

| Name                | Group | Material            | Kind        | Geometry                                                                   |
|---------------------|-------|---------------------|-------------|----------------------------------------------------------------------------|
| `door_plate`        | door  | `ss304_20ga_yellow` | sheet_metal | `WARN_PLATE`, centered at X=0, `WARN_ZC`. Two rivet holes                  |
| `door_plate_rivets` | door  | `stainless_rod`     | bought      | Two 1/8 inch 304 blind rivets at `WARN_RIVETS`, through the door skin only |
| `door_plate_text`   | door  | `ink_black`         | print       | `WARN_LINES` in Jost with 8 mm capitals, and an upright rule at each end   |

The plate says "SOLDER OVEN" and "NOT FOR FOOD", on two lines. Do not add other text.

- The plate is 128 x 28. It sits in the middle of the band between the window border and the door's lower edge.
- The letters are engraved and filled with black enamel. The background is safety yellow baked enamel. Do not use vinyl.
- Ask the shop for an enamel rated above the oven's highest setting. The door's real surface temperature is not known.
- `artwork/warning_plate.svg` is the true-size artwork. The shop also needs `dxf/door_plate.dxf`. `step/door_plate.step` shows the blank without its lettering.
- The model shows the lettering as thin ink on the face. It does not model the engraving depth.

## Renders

`render/render_purah.sh` copies `render/`, `meshes/` and the vendor models to purah. It builds `nuflow.blend` there, renders the views and copies the results back. Blender never runs on the Mac.

| View              | Shows                                                                                                                                                      |
|-------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `front`           | The concept framing                                                                                                                                        |
| `three_quarter`   | Front and right side, with the door switch cover                                                                                                           |
| `closeup_panel`   | Front panel and warning plate, seen from panel height                                                                                                      |
| `closeup_vfd`     | Display dots, grid mesh and filaments                                                                                                                      |
| `door_open`       | Board, rails and baffle                                                                                                                                    |
| `cutaway`         | The left half, cut at X = 0. The fan, element and board stay whole. Arrows show the chamber airflow                                                        |
| `electronics_bay` | The bay from above. The oven floor, feet and front panel stay. The rest of the oven body, the chamber, the heat shield, the ledges and the foam are hidden |
| `exploded`        | Sheet metal parts only                                                                                                                                     |
| `rear`            | Rear panel, power cord, main switch and fuses                                                                                                              |

- The display shows the production REFLOW screen from `docs/firmware.md`. That screen names the SMALL BOARD recipe. The board in the chamber is `large_board`, a generic board with plain blocks as parts.
- The light inside the chamber is for the picture only. The real oven may have no lamp.
- The airflow arrows show the design intent. Nobody has measured the flow. Real air may take another path, because the grille and fan sizes are guesses.
- The front view is level with the panel, so the text on the emergency stop ring shows. The top of the oven and the face of the board do not show in that view.
- The panel, the welded corners and the stud heads are drawn as one surface. This is the look after filling, sanding and powder coating.

## Interfaces between modules

| Interface                             | Owner of the holes                                | Other side                                 | Parameters                             |
|---------------------------------------|---------------------------------------------------|--------------------------------------------|----------------------------------------|
| Panel brackets to the strip sides     | `oven_skin`                                       | `panel_mount_left`, `panel_mount_right`    | `PANEL_MOUNT_SCREW_Y`, `_Z`            |
| Baffle to the rear chamber wall       | `chamber_rear_wall`                               | `baffle_standoffs`                         | `BAFFLE_STANDOFFS`                     |
| Crossbars on the rack guides          | none                                              | `rack_guides`                              | `RACK_Z[0]`                            |
| Thermocouple and bulb ports           | `oven.py`                                         | Leads and capillary                        | `TC_PORT`, `BULB_PORT`                 |
| Tray to the oven floor                | `oven_floor`                                      | `bay_tray`, `tray_nuts`                    | `TRAY_SCREWS`                          |
| Vents                                 | `oven_floor`, `oven_skin`                         | `bay_tray`, `exhaust_grille`               | `INTAKE_WINDOW`, `EXHAUST_WINDOW`      |
| Ledges to the oven's sides            | `oven_skin`                                       | `bay_ledge_left`, `bay_ledge_right`        | `LEDGE_RIVETS`                         |
| Leads through the ledges              | `bay_ledge_left`, `bay_ledge_right`               | `internals.py`                             | `DOOR_LEAD_DOWN_Y`, `TC_LEAD_AT`       |
| Door switch leads                     | `oven_skin`, `door_switch_barrier`, `bay_divider` | `door_lead_*`                              | `DOOR_LEAD_*`, `DOOR_LV_CROSSING`      |
| Rear fittings                         | `oven_rear_panel`, `rear_adapter_*`               | `internals.py`                             | `REAR_CUTS`, `REAR_BODIES`, `ADAPTERS` |
| Boards, terminal block and ground bar | None. Mounting holes are left out                 | `internals.py`                             | `BAY_ITEMS`                            |
| Striker on the door                   | `door_shell`, rivet nuts                          | `door_striker`                             | `STRIKER_SCREWS`                       |
| Warning plate on the door             | `door_shell`                                      | `door_plate`, `door_plate_rivets`          | `WARN_RIVETS`, `WARN_RIVET_HOLE_D`     |
| Door switch bracket and cover         | `oven_skin`, rivet nuts                           | `door_switch_bracket`, `door_switch_cover` | `DS_LEG_SCREWS`, `DS_EAR_SCREWS`       |
| Divider and shield leg feet           | `bay_tray`                                        | `bay_divider`, `shield_leg_*`              | `WALL_STUDS`                           |
| Contactor, relay rail and fans        | `bay_divider`                                     | `internals.py`                             | `CONTACTOR_AT`, `BAY_FAN_Y`            |
| Door stops to the body front          | `oven_front_frame`, rivet nuts                    | `door_stops`, `door_stop_screws`           | `DOOR_STOPS`                           |
| High-limit bulb clips                 | `chamber_rear_wall`                               | `high_limit_bulb`, `clip_rivets`           | `BULB_CLIP_RIVETS`                     |
| Thermocouple clip                     | `chamber_liner`                                   | `thermocouple_clip`, `clip_rivets`         | `TC_CLIP_RIVET`                        |
| SSR plate to the tray                 | `bay_tray`                                        | `ssr_plate`                                | `SSR_PLATE_STUDS`                      |
| Finned blocks to the SSR plate        | `ssr_plate`, tapped                               | `ssr_fins_front`, `ssr_fins_rear`          | `SSR_FINS`                             |

Add the missing mounting holes to `bay_tray` after the parts on hand are measured.

## Holes to drill in the oven

| Where                      | Holes                                                                                                               | Parameters                                                   |
|----------------------------|---------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------|
| Both sides, at the strip   | Two M3 clearance holes on each side                                                                                 | `PANEL_MOUNT_SCREW_Y`, `_Z`                                  |
| Right side                 | Seven 6.0, for rivet nuts. Two 10.0 for the door leads. One window, 134 x 36, and four rivet holes                  | `DS_LEG_SCREWS`, `DS_EAR_SCREWS`, `DOOR_LEAD_*`, `EXHAUST_*` |
| Both sides, for the ledges | Three 3.3 on each side                                                                                              | `LEDGE_RIVETS`                                               |
| Body front                 | Two 6.0, for rivet nuts                                                                                             | `DOOR_STOPS`                                                 |
| Floor                      | Six 4.5, four 5.5 at the feet, and one window, 212 x 24. Trim the rear lip in two places                            | `TRAY_SCREWS`, `OVEN_FEET`, `INTAKE_WINDOW`, `LIP_NOTCHES`   |
| Rear panel                 | Three round holes, three windows and eight 5.0 holes for rivet nuts. The lower rivet nuts also pass the floor's lip | `REAR_CUTS`, `ADAPTERS`, `ADAPTER_SCREWS`                    |
| Door, right edge           | Two 6.0, for rivet nuts                                                                                             | `STRIKER_SCREWS`                                             |
| Door, front skin           | Two 3.3                                                                                                             | `WARN_RIVETS`                                                |
| Chamber, left wall         | One 10.0 and one 3.3                                                                                                | `TC_PORT`, `TC_CLIP_RIVET`                                   |
| Chamber, rear wall         | Four 4.5, two 3.3 and one 6.8                                                                                       | `BAFFLE_STANDOFFS`, `BULB_CLIP_RIVETS`, `BULB_PORT`          |

The bulb clip rivets set 6.2 from the element. Check the real distance before you drill.

## Assembly order

Electronics unit:

1. Cut the windows and holes in the oven. Trim the floor's rear lip. Fit the grommets and the exhaust grille.
2. Rivet the side ledges to the oven's sides and the front ledge to them. Bond the foam strips below the ledges. Feed the door switch leads and the thermocouple leads through the ledges.
3. On the bench, fit the finned blocks to the SSR plate and the plate to the bare tray, with thermal grease. Fit the divider, the legs, the boards and the mains parts. Connect the wires inside the unit.
4. Test the grounds. Screw on the heat shield. Fit the edge trims and the foam at the divider and at the shield's rear edge.
5. Slide the unit in through the strip opening, under the ledges, until its nuts line up with the holes in the floor.
6. Put in the six tray screws from below. Connect the oven's ground wires to the main ground stud.
7. Feed the high-limit capillary, the heater wires and the fan wires through the notch in the shield. Close the notch with foam.
8. Connect the rear fittings. Fit the rear panel with its two adapter plates.
9. Plug in the thermocouples and the door switch leads.
10. Slide the liner over the emergency stop's contact blocks. Fit the panel brackets, connect the panel wiring and fit the panel.
11. Check the foam with smoke, as [Airflow](#airflow) describes.

Board frame:

1. Put the four collars on the lowest guide wires.
2. On the bench, screw the two crossbars, the two rails and the stops together.
3. Slide the frame in 6 above its final height. Lower it so the notches sit on the wires and the rear crossbar is between the collars.

`check.py` moves the unit, the rear panel and the board frame along these paths and looks for collisions.

## Service

The electronics unit slides out to the front.

1. Unplug the power cord. Let the oven cool.
2. Unplug the thermocouples and the USB cable.
3. Remove the rear panel screws. Pull the rear panel back and unplug the wires of its fittings. The high-limit thermostat stays on the panel.
4. Remove the four corner screws with a 2 mm hex key. Pull the front panel forward and unplug its wiring.
5. Unplug the door switch leads, the heater, the fan and the ground wires.
6. Turn the oven on its back edge or lift one side, with a second person. Remove the six screws below the floor.
7. Slide the unit out. Then remove the heat shield. The ledges and their foam stay in the oven.

- Every wire that leaves the unit needs a plug. The mains plugs must be insulated and rated for the current.
- The capillary has about 446 of slack. Coil it behind the chamber. Do not kink it.
- Check the ground connection of the tray, the panel, the rear panel, the adapter plates and the exhaust grille after every service.
- Replace foam that stays flat or is torn. A gap lets hot air reach the SSR and the boards.

## Clearances

`python3 params.py` checks these values. `check.py` measures the finished shapes and lists more.

| Clearance                                                                | Required                    | Now                                                                  |
|--------------------------------------------------------------------------|-----------------------------|----------------------------------------------------------------------|
| Under the board                                                          | 15                          | 20.1 to the screw heads                                              |
| Above the board                                                          | 25                          | 121                                                                  |
| Board area                                                               | 170 x 100, goal 250 x 200   | Goal met                                                             |
| Direct infrared path to the goal area                                    | None                        | None                                                                 |
| Bulb to element                                                          | No contact                  | 20 to the bulb, 10.5 to its metal clips                              |
| Clip rivets to element                                                   | 5                           | 6.2                                                                  |
| Openings around the baffle compared with the collar hole                 | No smaller                  | Met. The grille is not included                                      |
| Open grille area inside the collar, compared with the 75 cm² collar hole | No smaller                  | **Unknown.** 28 cm² inside and 50 cm² outside, with a guessed grille |
| Spare plunger travel with the door closed                                | 2                           | 2.2 at worst                                                         |
| Door angle that opens both switches                                      | Under 1.5 degrees           | 0.98 at worst                                                        |
| Panel cutout to the outside of a bend                                    | 10                          | 13.9                                                                 |
| Display board and emergency stop, in height, inside the flanges          | 1                           | 1.4 and 1.3                                                          |
| Display glass and nub to the panel                                       | 2                           | 3.0                                                                  |
| Display nub to every other part                                          | 1                           | 3.1, to the lens                                                     |
| Warning plate to the window border and the door edge                     | 3                           | 4.75                                                                 |
| Warning plate rivets to the glass                                        | 8                           | 13.9                                                                 |
| Display glass to its board                                               | 1                           | 7.5, with a guessed tube thickness                                   |
| Display adapter to the heat shield                                       | 5                           | 20                                                                   |
| Electronics unit to the strip opening, in height                         | 1                           | 1.6                                                                  |
| Board frame to the rack uprights, each end                               | 2                           | 3.0                                                                  |
| Air gap above the heat shield                                            | 4.9                         | 18.2                                                                 |
| Highest part to the heat shield                                          | 3                           | 4.6, at the fans                                                     |
| Main breaker to the heat shield                                          | 0.5                         | 0.6                                                                  |
| Bay depth                                                                | 442, assumed 447            | **Unknown**                                                          |
| Low-voltage parts to mains parts                                         | 10                          | 29.2                                                                 |
| Exhaust slots compared with the intake slots                             | No smaller                  | 17.7 and 15.5 cm²                                                    |
| Panel nuts to the bracket edge                                           | 4.8                         | 5.0                                                                  |
| Panel screw heads to the rounded edge                                    | 0                           | 0.8                                                                  |
| Shield screw heads to the ledges                                         | 1                           | 1.6                                                                  |
| Emergency stop liner to the foot bolt                                    | 0.1                         | 0.3                                                                  |
| Door switch 2 sleeve to the emergency stop                               | 10                          | 16.0                                                                 |
| Door switch 2 sleeve to the mains sleeve                                 | 10                          | 11.0                                                                 |
| Relay, SSR and detector wires to mains terminals                         | 10                          | 10.2, to the sleeve of the control board's supply                    |
| Air path between the two sides, or to the hot space                      | None over 3 mm              | None found                                                           |
| Door switch bracket to the door gap                                      | 50                          | 54.8                                                                 |
| Panel ground stud nut to the emergency stop                              | 5                           | 6.9                                                                  |

The baffle check compares areas only. It does not predict airflow. With the guessed grille, the fan draws all its air through 28 cm² inside the collar. This may be too little. Measure the grille, the fan wheel and the flow direction. Then set `BAFFLE_INTAKE_D`, and compare a heating test with and without the baffle.

## Sheet metal materials

| Key                 | Sheet                                    | Thickness | Inside radius | K-factor | Use                                          | Source                          |
|---------------------|------------------------------------------|-----------|---------------|----------|----------------------------------------------|---------------------------------|
| `crs_16ga`          | 16 ga A1008 steel, black powder coat     | 1.524     | 1.321         | 0.40     | Electronics bay, brackets, door switch parts | OSH Cut and SendCutSend         |
| `crs_16ga_cream`    | 16 ga A1008 steel, cream powder coat     | 1.524     | 1.321         | 0.40     | Front panel                                  | OSH Cut and SendCutSend         |
| `ss304_16ga`        | 16 ga 304 stainless                      | 1.524     | 1.524         | 0.44     | Every sheet part in the chamber, striker     | Radius and K-factor are guesses |
| `ss304_20ga`        | 20 ga 304 stainless                      | 0.914     | 0.914         | 0.44     | Heat shield                                  | Radius and K-factor are guesses |
| `ss304_20ga_yellow` | 20 ga 304 stainless, yellow baked enamel | 0.914     | none          | none     | Door warning plate, flat                     | No bends                        |

- Do not use galvanized steel anywhere.
- Keep powder coat, plated hardware and plastic out of the chamber.
- Mask the powder coat at each ground point. Ground the panel, the tray, the divider, the heat shield, the ledges, the brackets, the baffle, the rear panel, both adapter plates, the exhaust grille and the SSR plate.
- Do not rely on rivets for the ground of the exhaust grille or the ledges. Use a ground screw on bare metal, or mask the powder coat at the rivets and test the joint.
- Test each of these parts, including the exhaust grille and `rear_adapter_lv`. The resistance to the ground pin of the plug must be under 0.1 Ω.
- Give each flat pattern to the shop with its folded STEP file. Shops may use their own bend values.
