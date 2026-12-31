# Thermocouple reader

This board reads three thermocouples and sends the temperatures to the controller over SPI. It mounts outside the hot zone, near the cable exit.

**Status:** revision 1 ordered from OSH Park on 2026-12-30, one set of three. Parts for one board are ordered. Not built or tested. Use a new revision number for any later change.

![Top](renders/tc_reader_top.png)

## Channels

| Channel | Printed label | Socket | Chip | Chip select |
|---------|---------------|--------|------|-------------|
| 1       | TC 1          | J101   | U101 | CS_1        |
| 2       | TC 2          | J201   | U201 | CS_2        |
| 3       | TC 3          | J301   | U301 | CS_3        |

The front of the board has the printed labels. The back has only the channel numbers. Any channel can measure any type K thermocouple.

In Nuflow, the channels have fixed uses. During profiling with the optional [reference board](../ref_zones.md), channel 1 is the hottest place, 2 is the center and 3 is the coldest. In production, channel 1 is a second air sensor.

Each channel has the same parts:

- An Omega PCC-SMP-K socket for a miniature type K plug.
- A MAX31855KASA+ converter.
- A ferrite bead in series with each thermocouple line.
- A 10 nF capacitor across T+ and T-.
- A 100 nF supply capacitor.
- A 10 k pull-up on the chip select. It keeps the chip off DO while the controller resets.

## Key dimensions

| Item                    | Value                                             |
|-------------------------|---------------------------------------------------|
| Board                   | 51 x 74 mm, 2 layers, 1.6 mm, ENIG                |
| Mounting holes          | Four M3, unplated, 43.5 x 66.5 mm apart           |
| Hole to board edge      | 3.75 mm from hole center                          |
| Copper around each hole | None within 3.6 mm of the hole center             |
| Socket pitch            | 20 mm. An Omega SMPW plug is 16.8 mm wide         |
| Socket front            | 0.5 mm past the left board edge                   |
| Height above the board  | About 6.7 mm at the sockets, without plugs        |
| Room for mated plugs    | About 21 mm from the socket front, plus wire bend |

## Cable, J1

J1 is a JST PH header with 7 pins. The mating housing is PHR-7.

| Pin | Name | Direction           |
|-----|------|---------------------|
| 1   | 3V3  | Supply, 3.3 V only  |
| 2   | GND  | Supply              |
| 3   | SCK  | From the controller |
| 4   | DO   | To the controller   |
| 5   | CS_1 | From the controller |
| 6   | CS_2 | From the controller |
| 7   | CS_3 | From the controller |

- The MAX31855 absolute maximum supply is 4.0 V. A 5 V supply destroys the chips.
- Logic inputs must stay below the supply voltage plus 0.3 V.
- The controller pulls one chip select low at a time.

## Thermocouples

- The Labfacility XE-3586-001 plugs straight in. Its two blades have different widths, so it fits only one way.
- With the plug opening at the left, minus is at the top and plus is at the bottom.
- Keep every thermocouple junction electrically isolated from GND, from the chassis and from the other junctions. The MAX31855 reports a fault when a thermocouple touches GND.
- Each chip measures the cold junction with its own die. Keep fans, transformers and hot air away from the board.

## Assembly

1. Solder U101, U201 and U301. Pin 1 is at the triangle, nearest the minus socket pin.
2. Solder the 0805 parts.
3. Clip a bracket over each socket. Press the socket flat on the board, with the opening past the edge.
4. Solder the two signal pins, then the two bracket legs. Thermocouple alloy is hard to wet, so use extra flux.
5. Solder J1. Pin 1 is at the `3V3` label.
6. Before power, measure between `3V3` and `GND`. There must be no short.
7. Measure from the `+` socket contact to U pin 3, and from the `-` contact to U pin 2. Each must read less than 1 ohm.
8. Power the board from 3.3 V. Plug in one thermocouple and warm the bead with your fingers. The reading must rise.

If the reading falls when the bead warms up, the polarity is reversed.

## Files

| Path                                 | Contents                              |
|--------------------------------------|---------------------------------------|
| `tc_reader.kicad_pro`                | KiCad 10 project                      |
| `lib/`                               | Socket symbol, footprint and 3D model |
| `parts/tc_reader_parts.csv`          | Parts list with DigiKey numbers       |
| `gerbers/tc_reader_rev1_oshpark.zip` | Upload for OSH Park, revision 1       |
| `renders/`                           | Board images and the schematic PDF    |

The PCC-SMP-K-5 is a pack of five sockets. One pack covers this board.

## Socket footprint

The hole pattern comes from the Omega PCC-SMP drawing. The published SparkFun MAX31855K breakout uses the same pattern and polarity.

| Feature                   | Omega drawing | SparkFun  | This board |
|---------------------------|---------------|-----------|------------|
| Signal pin spacing        | 13.7 mm       | 13.716 mm | 13.7 mm    |
| Bracket hole spacing      | 15.7 mm       | 15.748 mm | 15.7 mm    |
| Signal row to bracket row | 13.5 mm       | 13.462 mm | 13.5 mm    |
| Hole diameter             | 1.77 mm       | 1.778 mm  | 1.78 mm    |

The 3D model is a simple block model. It has the drawing's outer dimensions.

## Rebuild

`../tools/tc_reader_build.py` generates the libraries, schematic, board and parts list. It overwrites manual edits. Run these commands from `pcb/tools`:

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tc_reader_build.py
./tc_reader_check.sh
```

`tc_reader_check.sh` runs ERC, DRC and the polarity check. It then exports the renders and the gerbers. `tc_reader_socket_model.py` rebuilds the socket 3D model and needs FreeCAD's Python.
