# Parts

Prices are estimates unless a source is linked. Prices were checked on 2026-12-30.

## On hand or ordered

The DigiKey parts and the `tc_reader` boards were ordered on 2026-12-30.

| Part                                   | Qty           | Notes                                                                                                                                                                                    |
|----------------------------------------|---------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Gaggiuino control board                | About 10      | Has a 5 V, 2 A Mean Well IRM-10-5 supply and a MAX31855K thermocouple reader (U2)                                                                                                        |
| STM32F411CEU6 BlackPill                | 2 ordered     | Check the chip marking and pin labels                                                                                                                                                    |
| Noritake CU40025SCPB-U5A display       | About 20      | 40 x 2 characters, vacuum fluorescent (VFD). Needs 5 V and 18 V                                                                                                                          |
| VFD adapter v4                         | On hand       | Connects the display to I2C. Tested with a Pico 2                                                                                                                                        |
| 18 V boost converter                   | On hand       | Makes the display's 18 V from 5 V. Used in the adapter test                                                                                                                              |
| Adafruit I2C QT rotary encoder         | On hand       | Knob with push switch. Confirm the exact board                                                                                                                                           |
| Omron Z-15GQ-B switch                  | 2             | Plunger switch, 15 A at 125 VAC. Both are used as the door switch                                                                                                                        |
| 2.8" 240 x 320 SPI capacitive display  | 1 ordered     | Spare. Not used in the MVP                                                                                                                                                               |
| Avantco CO-14 convection oven          | 1 shipped     | 120 V, 1440 W, 12 A. Ordered 2026-12-30 for $294.96 with tax                                                                                                                             |
| Kapton tape                            | On hand       | Holds the beads during profiling                                                                                                                                                         |
| Solid state relay (SSR)                | 1 ordered     | Schneider SSP1A125BDT: 25 A, zero-cross, 3-32 VDC input, thermal pad included. DigiKey 4008-SSP1A125BDT-ND. $24.97                                                                       |
| SSR heatsink                           | 1 ordered     | Schneider SSP1HP08, 60 mm deep. It may not fit under the chamber. Measure the oven, then choose this or the SSR plate. DigiKey 4008-SSP1HP08-ND. $13.36                                  |
| Test reader board (not a thermocouple) | 1 ordered     | Adafruit 269: MAX31855K, type K. Used for the oven heating test and early firmware. Power `Vin` from 3.3 V. DigiKey 1528-1000-ND. $14.95                                                 |
| Thermocouples                          | 4 ordered     | Labfacility XE-3586-001: type K, 0.3 mm wire (about 28 AWG), fiberglass, bare bead, 1 m, 350 °C, mini plug. Three for the reader and one spare. DigiKey 5425-XE-3586-001-ND. $15.17 each |
| Air thermocouple                       | 1 ordered     | Adafruit 270: type K, 24 AWG, glass braid, bare bead and bare wire ends, 1 m, 500 °C. DigiKey 1528-2684-ND. $9.95                                                                        |
| Thermocouple sockets                   | 1 ordered     | Omega PCC-SMP-K-5: pack of five for the reader. DigiKey 5880-PCC-SMP-K-5-ND. $48.91                                                                                                      |
| USB isolator                           | 1 ordered     | Adafruit 2107: ADuM4160, set to full speed. For logging on mains power. Use a USB cable with the 5 V wire cut on the BlackPill side. DigiKey 1528-1784-ND. $34.95                        |
| `tc_reader` circuit boards             | 3 ordered     | Revision 1, from OSH Park. $29.25                                                                                                                                                        |
| `tc_reader` parts                      | 1 set ordered | Chips and sockets for one board. Spares of the small parts. The J1 crimp contacts are on hand                                                                                            |

## Buy now

| Part                   | Qty | Specification                                                                                                                                                                                                                | Estimate   |
|------------------------|-----|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------|
| SSR plate              | 1   | Aluminum, 150 x 210 x 6 mm, with two finned blocks, 135 x 50 x 25 mm. It mounts inside the oven body. See [enclosure/SPEC.md](../enclosure/SPEC.md). Buy it after the oven is measured. The heatsink on order may replace it | Not priced |
| I2C level shifter      | 1   | Bidirectional, 3.3 V to 5 V. Candidate: Adafruit 757                                                                                                                                                                         | $4         |
| START and STOP buttons | 2   | Momentary, normally open, panel mount                                                                                                                                                                                        | Not priced |

The SSR makes about 1.2 W of heat per amp. At 15 A that is about 18 W. The plate is estimated at 54 °C at 15 A, or 78 °C with weak fans and a small air leak. The 70 °C thermostat would stop the run in the second case. Measure the plate during tuning.

### Thermocouples and reader

- The thermocouple reader and its parts list are in [pcb/tc_reader](../pcb/tc_reader/README.md). The parts list includes the socket pack.
- Leave the plugs on all four XE-3586-001. Three fit the reader. The fourth is a spare.
- Connect the Adafruit 270 to the control board's green terminal. It measures the air. Its bare wires also fit the Adafruit 269 for the oven heating test.
- Cut the heat shrink off the bead end of the Adafruit 270. It is not suitable above 250 °C.
- Hang the air bead in the air stream at board height, beside the board. Fix it so that it stays in the same place.
- Keep the air bead off all metal. The MAX31855 reports an error if the bead touches ground.
- Warm the bead by hand and check that the reading rises. If it falls, swap the wires.

### Not needed for the MVP

| Part                              | Decision                                                             |
|-----------------------------------|----------------------------------------------------------------------|
| Second SSR                        | Optional spare. A failure stops the oven until a replacement arrives |
| Reference board mounting hardware | Wait until the reference board is used                               |
| More display modules              | Do not buy                                                           |

## Buy after the oven is inspected

The oven draws 12 A. Confirm that on its rating label before buying these parts.

| Part                     | Qty | Specification                                                                                                                                                                                               |
|--------------------------|-----|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Contactor                | 1   | Two normally open 30 A poles, 120 VAC coil. Candidate: Finder 66.82.8.120.4300. No stock was found, so ask a distributor. The second pole feeds the contactor state detector. The ABB DP30C2P-1 is too tall |
| Contactor state detector | 1   | 120 VAC input, isolated 3.3 V output. Not designed                                                                                                                                                          |
| High-limit thermostat    | 1   | Manual reset, normally closed, 288-300 °C (550-572 °F), rated for at least 15 A at 120 VAC. Candidate: Selco CAP-MR-572-B. Not confirmed                                                                    |
| Emergency stop           | 1   | Latching, normally closed contact, 120 VAC, finger-safe terminals. 30 mm head                                                                                                                               |
| Door switch bracket      | 1   | Grounded metal. Holds both Z-15GQ-B switches outside the chamber, with a cover over the 120 VAC terminals                                                                                                   |
| Electronics thermostat   | 1   | Normally closed, opens at 70 °C, 120 VAC, automatic reset. Candidate: Honeywell 2455R 82-195 L70C. Not confirmed                                                                                            |
| Safety relay             | 1   | 5 V coil, contact rated for the contactor coil                                                                                                                                                              |
| Main fuse or breaker     | 1   | 15 A                                                                                                                                                                                                        |
| Control fuse             | 1   | 1 A, for the control board and contactor coil                                                                                                                                                               |
| Fan fuse                 | 1   | Sized from the fan's label                                                                                                                                                                                  |
| Wire                     | -   | 12 AWG for heater current. 250 °C or higher near the chamber                                                                                                                                                |
| Insulation               | -   | Ceramic fiber or aerogel blanket, sealed behind foil or sheet metal                                                                                                                                         |
| Baffle                   | 1   | Stainless or aluminized steel. No galvanized steel                                                                                                                                                          |
| Board rails              | 2   | Stainless, adjustable width                                                                                                                                                                                 |
| Electronics tray         | 1   | Grounded metal tray, divider and heat shield inside the oven body. See [enclosure/README.md](../enclosure/README.md)                                                                                        |
| Cooling fans             | 2   | Noctua NF-A4x20 5V. They pull room air across the electronics and the SSR plate                                                                                                                             |
| Low-voltage wire sleeve  | -   | 600 V, 200 °C. For low-voltage wires on the mains side                                                                                                                                                      |

## Oven

The oven is an Avantco CO-14. Its interior is 356 x 292 x 216 mm (W x D x H), from the manual. The fan is at the rear. The element layout, the wiring and the heating rate are not known yet.

| Item          | Value                                                                   |
|---------------|-------------------------------------------------------------------------|
| Interior      | At least 300 x 250 x 150 mm (W x D x H). `large_board` is 170 x 100 mm |
| Power         | 1400-1800 W at 120 V                                                    |
| Fan           | Built-in convection fan                                                 |
| Controls      | Mechanical knobs. These are easier to bypass than a digital board       |
| Interior face | Bare or aluminized metal. No nonstick coating                           |

### Heating test

Inspect the wiring with the oven unplugged, then do this test before changing the oven. The seller may refuse a used oven, so do not count on a return.

1. Connect the Adafruit 269 to a BlackPill on USB power.
2. Tape a thermocouple to a scrap PCB with Kapton tape.
3. Put the PCB in the middle of the oven.
4. Put the oven on a circuit with no other load. Set maximum heat with the fan on.
5. Log the board temperature every 5 seconds until it reaches 240 °C or the oven's thermostat turns the heat off.
6. Stop at 250 °C, or after 10 minutes.

The target is 1 °C/s or faster from 150 °C to the highest temperature reached. A rate of 0.7 °C/s is workable, because insulation will help. Below that, add insulation or another heater.

## Parts to avoid

- Unbranded or Fotek "SSR-40DA" relays. Counterfeits are common.
- Grounded-tip thermocouples. The MAX31855 does not work reliably with them.
- Any oven that will be used for food again.
