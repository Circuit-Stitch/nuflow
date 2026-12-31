# Nuflow

Nuflow is a solder reflow oven for assembling Circuit Stitch boards in house. It is a converted Avantco CO-14 convection oven, controlled by a spare Gaggiuino control board and a front panel with a 40 x 2 character display, a rotary encoder and START and STOP buttons.

**Status:** planning. Nothing is built or tested.

## Requirements

| Item                  | Value                                                             |
|-----------------------|-------------------------------------------------------------------|
| Evenly heated area    | Must fit `large_board`. The target is 250 x 200 mm where practical |
| Evenness target       | 10 °C or less across the representative assembly at peak          |
| Tallest part          | 25 mm (assumed)                                                   |
| Clearance under board | 15 mm, for parts on the second side                               |
| Solder                | SAC305, Sn63Pb37 and SnBi. One alloy is validated first           |
| Supply                | 120 V, 60 Hz                                                      |
| Representative board  | Generic, 170 x 100 mm                    |

## How it works

- A fan moves hot air around the board.
- A metal baffle blocks direct infrared from the elements.
- The firmware controls the air temperature with a saved recipe.
- Each recipe is found once, with three thermocouples on a sacrificial board. Production boards do not need thermocouples.
- A thermostat and a contactor can each cut heater power without the firmware.

## Documents

| File                                                   | Contents                                     |
|--------------------------------------------------------|----------------------------------------------|
| [docs/mvp.md](docs/mvp.md)                             | Scope, definition of done, blockers and plan |
| [docs/future.md](docs/future.md)                       | Deferred features                            |
| [docs/parts.md](docs/parts.md)                         | Parts list and oven requirements             |
| [docs/wiring-and-safety.md](docs/wiring-and-safety.md) | Mains wiring, pin map, safety and checks     |
| [docs/firmware.md](docs/firmware.md)                   | Firmware structure, faults and profiles      |
| [pcb/README.md](pcb/README.md)                         | Circuit boards, their status and order files |
| [enclosure/README.md](enclosure/README.md)             | 3D model, sheet metal files and renders      |

## Next steps

The plan and the blockers are in [docs/mvp.md](docs/mvp.md). The first three actions are:

1. Inspect the oven when it arrives.
2. Find a qualified person to review the mains wiring.
3. Read a thermocouple with the BlackPill and the Adafruit 269 on USB power.

## Open items

- Choose the first solder alloy.
- Confirm the tallest part.
- Confirm the encoder board and test it on one I2C bus with the display.
- Confirm the control board version and pin map.
- Design the watchdog circuit.
- Design the contactor state detector.
