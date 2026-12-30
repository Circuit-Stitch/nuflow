# Reference boards

Three small boards stay inside the oven. Each one holds a type K thermocouple bead. The firmware uses them to estimate the temperature of a real board.

**Status:** designed and rule-checked. Not ordered, built or tested.

| Project  | Layers | Copper, total | Board thickness | OSH Park, three copies |
|----------|--------|---------------|-----------------|------------------------|
| `ref_2l` | 2      | 71.2 µm       | 1.626 mm        | $6.98                  |
| `ref_4l` | 4      | 121.4 µm      | 1.542 mm        | $13.95                 |
| `ref_6l` | 6      | 156.4 µm      | 1.537 mm        | $20.93                 |

Each board is 1.395 square inches. Prices are calculated from the listed rates of $5, $10 and $15 per square inch. Thickness includes solder mask.

## Layout

The outline, holes and top side are the same on all three boards. Only the layer count, the stackup and the printed number differ.

| Feature          | Size                                                                     |
|------------------|--------------------------------------------------------------------------|
| Outline          | 30 x 30 mm, 2 mm corner radius                                           |
| Copper           | One pour named THERMAL on every layer, 0.5 mm from the edge              |
| Standoff holes   | Four 3.2 mm unplated holes, 22 mm apart, 4 mm from the edges             |
| Standoff keepout | No copper on any layer within 5 mm of the hole center                    |
| Weave holes      | Two 3 mm unplated holes, 5 mm apart                                      |
| Lacing holes     | Two 1.5 mm unplated holes, 4.4 mm apart                                  |
| Cable keepout    | No copper on any layer within 1 mm of the weave and lacing holes         |
| Bead clamp       | One 2.4 mm plated hole with a 6.5 mm bare copper landing on both sides   |
| Vias             | 50 vias, 0.3 mm drill. 21 of them surround the clamp.                    |

The keepouts remove about 44% of the copper area. The remaining copper is one unbroken piece per layer.

## Parts for each board

- One M2 x 8 mm stainless screw and two 5 mm stainless washers.
- One M2 all-metal stainless lock nut, or a plain stainless nut with a stainless spring washer. Do not use a nylon-insert nut. Nylon softens at oven temperature.
- One short piece of stainless wire, about 0.5 mm thick, for the cable tie.
- Four M3 metal standoffs, 10 mm or longer, with screws. Heads and washers must be 9 mm wide or less.

## Assembly

1. Lay the cable on the top side, from the CABLE edge to the first 3 mm hole.
2. Pass the bead end down through the first 3 mm hole and up through the second. The mini plug does not fit through.
3. Put the bead on the bare copper, on the side of the M2 hole nearest the cable.
4. Clamp the bead with the M2 screw and a washer. Put the second washer and the nut on the bottom. If you use a spring washer, put it between that washer and the nut.
5. Put a short piece of bare wire of the bead's thickness under the opposite side of the washer. It keeps the washer level.
6. Pass the stainless wire through the two lacing holes and twist it over the cable braid.
7. Mount the board on its standoffs.
8. Check with a multimeter that the thermocouple has no connection to the chassis. The MAX31855 reports a fault if it does.

Do not use solder or solder paste. It melts in use.

The bead, the clamp screw and all board copper are connected. Keep the clamp screw and nut away from the chassis.

## Clamp checks

The clamp can loosen as the board heats and cools. A loose bead reads closer to air temperature, so the firmware gets a wrong board temperature. The firmware does not always detect this.

1. Do every check with the oven off and the board at room temperature.
2. Retighten the clamp after each of the first three runs.
3. Check the clamp before every later session. The bead must not move when you pull lightly on the cable between the bead and the nearest weave hole.
4. If the bead moved, seat it on the bare copper again and tighten the clamp.
5. After any adjustment, repeat the multimeter check from the assembly steps.

## Heat capacity

The three boards have nearly the same heat capacity.

| Project  | FR4       | Copper    | Total     | Per area        | Per area, full copper |
|----------|-----------|-----------|-----------|-----------------|-----------------------|
| `ref_2l` | 2.375 J/K | 0.123 J/K | 2.498 J/K | 0.297 J/(cm² K) | 0.307 J/(cm² K)       |
| `ref_4l` | 2.166 J/K | 0.210 J/K | 2.376 J/K | 0.282 J/(cm² K) | 0.299 J/(cm² K)       |
| `ref_6l` | 2.104 J/K | 0.270 J/K | 2.374 J/K | 0.282 J/(cm² K) | 0.304 J/(cm² K)       |

- The spread is about 5%. The 2-layer board has the highest value because it has the most FR4.
- The 4 and 6 layer boards differ by about 0.1%.
- Expect all three to heat at almost the same rate in the same air stream.
- The main difference is copper thickness. The 6-layer board spreads heat sideways about 2.2 times better than the 2-layer board.
- A real board also carries parts, which these boards do not represent. The saved offset for each board design is still necessary.

The calculation uses 1.85 J/(cm³ K) for FR4 and 3.45 J/(cm³ K) for copper. These are typical room-temperature values, not measurements. It leaves out solder mask, via plating, the clamp hardware and the standoffs.

## Limits

- The clamp presses on FR4, which softens above its glass transition. The loss of clamp force over repeated runs is not measured. Three runs is a starting point, not a tested interval.
- The laminates have a glass transition near 175-190 °C. Repeated runs to 250 °C age them. Inspect for blisters and dark areas, and replace the board when they appear.
- The metal standoffs carry heat between the board corners and the chassis. The effect on the reading is not measured.

## Rebuild

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 pcb/tools/ref_boards_build.py
```

The script overwrites all three projects and discards manual edits. It runs without a window. It writes these files:

| Path                        | Contents                                          |
|-----------------------------|---------------------------------------------------|
| `lib/nuflow.pretty`         | The four `RefBoard_*` footprints                  |
| `lib/nuflow_ref.kicad_sym`  | Symbols                                           |
| `ref_*/renders`             | Top and bottom images, schematic PDF              |
| `ref_*/reports`             | Electrical and design rule check results          |
| `ref_*/gerbers`             | Zip file for OSH Park                             |

Check the layer order in the OSH Park preview before ordering.
