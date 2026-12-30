# Three-zone reference board

One 4-layer board holds three type K beads. Each bead sits on a zone with a different amount of copper. It is an alternative to the three separate boards in [ref_boards.md](ref_boards.md).

**Status:** designed and rule-checked. Not ordered, built or tested.

![Top](ref_zones/renders/ref_zones_top.png)

## Zones

| Zone     | Copper                    | Vias             | Heat capacity   | Compared with zone 1 |
|----------|---------------------------|------------------|-----------------|----------------------|
| 1 LIGHT  | Top layer only, 50% hatch | None             | 0.262 J/(cm² K) | 0%                   |
| 2 MEDIUM | Solid top and bottom      | 46, edge only    | 0.279 J/(cm² K) | +7%                  |
| 3 HEAVY  | Solid on all four layers  | 132, 1.5 mm grid | 0.285 J/(cm² K) | +9%                  |

- The values are calculated from the filled copper. They leave out solder mask, via plating and the clamp hardware.
- The clamp hardware adds the same heat capacity to each zone, so the real spread is smaller.
- The laminate holds most of the heat, and it is the same in all three zones.

## Layout

| Feature       | Size                                                     |
|---------------|----------------------------------------------------------|
| Outline       | 46 x 53 mm, 3.78 square inches                           |
| Price         | $37.79 for three copies, from the listed OSH Park rate   |
| Zone copper   | 22 x 15 mm                                               |
| Thermal slots | Two unplated drill slots, 22 x 2.5 mm, between the zones |
| Standoffs     | Four 3.2 mm unplated holes, 36.5 x 18.5 mm apart         |
| Bead clamp    | One 2.4 mm plated hole in each zone, for an M2 screw     |

- The slots are in the drill file. The board outline is one closed shape.
- Zone 1 has a 3 mm copper ring around the clamp hole on the other three layers. The hole plating needs it.
- The three zones are not connected to each other. Keep the clamps away from each other and from the chassis.

Use the parts, assembly steps and clamp checks in [ref_boards.md](ref_boards.md) for each zone.

## Rebuild

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 pcb/tools/ref_zones_build.py
```

The script overwrites `ref_zones` and discards manual edits. The zip file for OSH Park is in `ref_zones/gerbers`.
