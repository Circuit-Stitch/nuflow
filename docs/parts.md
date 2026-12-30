# Parts

Prices are estimates unless a source is linked. Prices were checked on 2026-12-30.

## On hand or ordered

| Part                                  | Qty       | Notes                                                                             |
|---------------------------------------|-----------|-----------------------------------------------------------------------------------|
| Gaggiuino control board               | About 10  | Has a 5 V, 2 A Mean Well IRM-10-5 supply and a MAX31855K thermocouple reader (U2) |
| STM32F411CEU6 BlackPill               | 2 ordered | Check the chip marking and pin labels                                             |
| 2.8" 240 x 320 SPI capacitive display | 1 ordered | Driver is ST7796S, ILI9341 or ST7789. Not confirmed                               |

## Buy now

| Part                                    | Qty | Specification                                                                                                                           | Estimate    |
|-----------------------------------------|-----|-----------------------------------------------------------------------------------------------------------------------------------------|-------------|
| Solid state relay (SSR)                 | 2   | Schneider SSP1A125BDT: 25 A, zero-cross, 3-32 VDC input, thermal pad included. One is a spare. DigiKey 4008-SSP1A125BDT-ND              | $24.97 each |
| SSR heatsink                            | 1   | Schneider SSP1HP08: panel mount, 72 x 60 x 60 mm, rated 0.82 °C/W. Mount with the fins vertical.                                        | $15-25      |
| Thermocouple module                     | 1   | Adafruit 269: MAX31855K, type K. Power `Vin` from 3.3 V.                                                                                | $15-20      |
| Reference and calibration thermocouples | 2   | Labfacility XE-3586-001: type K, 0.3 mm wire (about 28 AWG), fiberglass, bare bead, 1 m, 350 °C, mini plug. DigiKey 5425-XE-3586-001-ND | $15.17 each |
| Air thermocouple                        | 2   | Adafruit 270: type K, 24 AWG, glass braid, bare bead, 1 m, 500 °C. One is a spare.                                                      | $10 each    |

The SSR makes about 1.2 W of heat per amp. At 15 A that is about 18 W. The heatsink rises about 15 °C at its rated 0.82 °C/W. The data sheet does not give the airflow for that rating, so plan for 2-2.5 °C/W in still air, or a rise of 36-45 °C. Measure it during tuning.

### Reference PCB setup

- Use a piece of scrap 1.6 mm PCB, about 50 x 50 mm, with copper on both sides and no parts.
- Fix it to the rails beside the work area, inside the evenly heated zone. Real boards must not touch it.
- Cut the plug off one XE-3586-001 and connect the wires to the control board's green terminal.
- Attach the bead to a small, isolated copper pad with high-temperature epoxy rated for 300 °C or more. Do not use solder, because it melts during a run.
- Tie the wire to the PCB so that a pull does not reach the bead.
- Keep the bead and its pad away from grounded metal.
- Keep the plug on the second XE-3586-001. It measures real boards during calibration, with a multimeter that has a type K socket.

### Air thermocouple setup

- Cut the heat shrink off the bead end. It is not suitable above 250 °C.
- Hang the bead in the air stream at board height, 10-20 mm from the reference PCB.
- Keep the bead off all metal. The MAX31855 reports an error if the bead touches ground.
- Warm the bead by hand and check that the reading rises. If it falls, swap the wires. Some units have the colors reversed.

## Buy after the oven is chosen

| Part                   | Qty | Specification                                                                                     |
|------------------------|-----|---------------------------------------------------------------------------------------------------|
| Contactor              | 1   | 30 A contacts, 120 VAC coil, with an auxiliary contact                                            |
| High-limit thermostat  | 1   | Manual reset, normally closed, 288-300 °C (550-572 °F), rated above the heater current at 120 VAC |
| Emergency stop         | 1   | Latching, normally closed contact, 120 VAC                                                        |
| Door switch            | 1   | Two poles: one 120 VAC, one low voltage. Closed when the door is shut                             |
| Electronics thermostat | 1   | Normally closed, opens at 70 °C, 120 VAC                                                          |
| Safety relay           | 1   | 5 V coil, contact rated for the contactor coil                                                    |
| Main fuse or breaker   | 1   | 15 A for heaters up to 1500 W. 20 A, with 20 A cord and circuit, for 1500-1800 W                  |
| Control fuse           | 1   | 1 A, for the control board and contactor coil                                                     |
| Fan fuse               | 1   | Sized from the fan's label                                                                        |
| Wire                   | -   | 12 AWG for heater current. 250 °C or higher near the chamber                                      |
| Insulation             | -   | Ceramic fiber or aerogel blanket, sealed behind foil or sheet metal                               |
| Baffle                 | 1   | Stainless or aluminized steel. No galvanized steel                                                |
| Board rails            | 2   | Stainless, adjustable width                                                                       |
| Electronics enclosure  | 1   | Grounded metal, vented, separated from the chamber by an air gap                                  |

## Oven requirements

| Item          | Value                                                             |
|---------------|-------------------------------------------------------------------|
| Interior      | At least 300 x 250 x 150 mm (W x D x H)                           |
| Power         | 1500-1800 W at 120 V                                              |
| Fan           | Built-in convection fan                                           |
| Controls      | Mechanical knobs. These are easier to bypass than a digital board |
| Interior face | Bare or aluminized metal. No nonstick coating                     |

### Heating test

Do this test before changing the oven. The oven must stay returnable.

1. Tape a thermocouple to a scrap PCB with Kapton tape.
2. Put the PCB in the middle of the oven.
3. Set maximum heat with the fan on.
4. Log the board temperature every 5 seconds until it reaches 240 °C.
5. Stop at 250 °C, or after 10 minutes.

The target is 1 °C/s or faster between 150 and 240 °C. An unmodified oven that reaches 0.7 °C/s is still a candidate, because insulation will help.

## Parts to avoid

- Unbranded or Fotek "SSR-40DA" relays. Counterfeits are common.
- Grounded-tip thermocouples. The MAX31855 does not work reliably with them.
- Any oven that will be used for food again.
