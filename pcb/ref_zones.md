# Three-zone reference board

This board holds three type K beads. Each bead sits on a zone with a different amount of copper. Two copies are bolted together to make one reference.

**Status:** revision 1 ordered from OSH Park on 2026-12-30, one set of three. Not built or tested. Use a new revision number for any later change.

**Use:** optional. It checks repeatability and collects data. The [MVP](../docs/mvp.md) does not depend on it.

![Top](ref_zones/renders/ref_zones_top.png)

## Zones

| Zone     | Copper on each board | Vias             | One board       | Two boards      | Compared with zone 1 |
|----------|----------------------|------------------|-----------------|-----------------|----------------------|
| 1 LIGHT  | 50% hatch, top only  | None             | 0.143 J/(cm² K) | 0.286 J/(cm² K) | 0%                   |
| 2 MEDIUM | Solid, top only      | None             | 0.153 J/(cm² K) | 0.305 J/(cm² K) | +7%                  |
| 3 HEAVY  | Solid top and bottom | 132, 1.5 mm grid | 0.170 J/(cm² K) | 0.341 J/(cm² K) | +19%                 |

- The values are calculated from the filled copper. They leave out solder mask, via plating and the clamp hardware.
- The clamp hardware adds the same heat capacity to each zone, so the real spread is smaller.
- The 1.6 mm 4-layer reference board is calculated at 0.282 J/(cm² K).

## Layout

| Feature       | Size                                                           |
|---------------|----------------------------------------------------------------|
| Outline       | 46 x 53 mm, 3.78 square inches                                 |
| Board type    | OSH Park 2-layer service with 2 oz copper and 0.8 mm thickness |
| Price         | $18.85 for three copies, from the invoice                      |
| Stack         | Two boards, about 1.8 mm with copper and solder mask           |
| Zone copper   | 22 x 15 mm                                                     |
| Thermal slots | Two unplated drill slots, 22 x 2.5 mm, between the zones       |
| Standoffs     | Four 3.2 mm unplated holes, 36.5 x 18.5 mm apart               |
| Bead clamp    | One 2.4 mm plated hole in each zone, for an M2 screw           |

- The slots are in the drill file. The board outline is one closed shape.
- Zones 1 and 2 have a 3 mm copper ring around the clamp hole on the bottom. The hole plating needs it.
- Zone numbers match the channel numbers on the [thermocouple reader](tc_reader/README.md).
- The three zones are not connected to each other. Keep the clamps away from each other and from the chassis.

## Assembly

1. Clean both boards. Remove any rough spots on the edges.
2. Put one board on the other, both with the top side up. The zone numbers must line up.
3. Run the M3 standoff screws through both boards.
4. Fit one bead in each zone. Pass the cable and the M2 screw through both boards. Follow the parts, assembly steps and clamp checks in [ref_boards.md](ref_boards.md).

Do not put solder between the boards. It melts in every run. It absorbs heat near the peak temperature and can bridge the zones.

An order has three copies. Two make one reference and one is a spare.

## Export

After a change in KiCad, save the board and run this command from the repository folder:

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 pcb/tools/ref_zones_build.py --export-only
```

The script checks the saved board, then writes the renders, the reports and `ref_zones/gerbers/ref_zones_rev1_oshpark.zip`. It does not change the design files. The revision in the zip name comes from the title block. For a new revision, change the title block in the board and the schematic, and the printed label. Zip files of other revisions are kept.

Select the 2 oz, 0.8 mm service when you order.

The labels and logos were edited by hand in KiCad. The option `--discard-manual-edits` replaces the design without those edits.
