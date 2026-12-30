# Nuflow

Nuflow is a solder reflow oven. It is a converted convection toaster oven, controlled by a spare Gaggiuino control board and a 2.8" touch screen.

**Status:** planning. Nothing is built or tested.

## Requirements

| Item                  | Value                                                          |
|-----------------------|----------------------------------------------------------------|
| Evenly heated tray    | 250 x 200 mm                                                   |
| Evenness target       | 10 °C or less between any two points on the test board at peak |
| Tallest part          | 25 mm (assumed)                                                |
| Clearance under board | 15 mm, for parts on the second side                            |
| Solder                | SAC305, Sn63Pb37 and SnBi                                      |
| Supply                | 120 V, 60 Hz                                                   |
| Worst-case test board | Generic, 170 x 100 mm                 |

## How it works

- A fan moves hot air around the board.
- A metal baffle blocks direct infrared from the elements.
- One thermocouple is fixed to a reference PCB, a piece of scrap that stays in the oven. A second one measures the air.
- Each board design has a saved offset between the reference PCB and the real board.
- The firmware controls the estimated board temperature and limits the air temperature.
- A thermostat and a contactor can each cut heater power without the firmware.

## Documents

| File                                               | Contents                                   |
|----------------------------------------------------|--------------------------------------------|
| [docs/parts.md](docs/parts.md)                     | Parts list and oven requirements           |
| [docs/wiring-and-safety.md](docs/wiring-and-safety.md) | Mains wiring, pin map, safety and checks |
| [docs/firmware.md](docs/firmware.md)               | Firmware structure, faults and profiles    |

## Build order

1. Check the BlackPills and the display on USB power.
2. Trace the control board with a multimeter and confirm the pin map.
3. Buy the oven and measure its heating rate before changing it.
4. Add the insulation, baffle and board rails.
5. Build the mains wiring and pass every safety check with a lamp as the load.
6. Connect the heater and tune the control.
7. Map the tray temperature.
8. Calibrate the offset for the first board design, then solder a scrap board.

## Open items

- Confirm the tallest part.
- Read the display driver from the label on the module.
- Confirm the control board version and pin map.
- Design the watchdog circuit.
