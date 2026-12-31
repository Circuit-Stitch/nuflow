# Wiring and safety

This design is not reviewed or tested. Have a qualified person check the mains wiring before first power.

## Heater power

```mermaid
flowchart LR
    L[Line in] --> SW[Main switch] --> F[Main fuse]
    F --> K[Contactor]
    K --> HL[High-limit thermostat<br/>manual reset]
    HL --> SSR[SSR on aluminum plate]
    SSR --> H[Heater]
    H --> N[Neutral]
    F --> FF[Fan fuse] --> FAN[Convection fan] --> N
    F --> CF[Control fuse] --> PCB[Control board supply] --> N
```

All heater current passes through the contactor, the thermostat and the SSR. Any one of them can stop the heat.

The fan does not pass through the contactor. It keeps running after a trip and stops with the main switch.

## Contactor coil

```mermaid
flowchart LR
    CF[Control fuse] --> ES[Emergency stop] --> DS[Door switch 1] --> ET[Electronics thermostat 70 °C] --> SR[Safety relay contact] --> COIL[Contactor coil] --> N[Neutral]
```

The safety relay closes only while the watchdog circuit receives pulses from the firmware. A stopped or steady signal opens the relay.

The electronics thermostat closes again as it cools, at about 55 °C. The firmware must latch a fault when the contactor opens during a run. The contactor then stays open until a person clears the fault.

The contactor has no auxiliary contact. Its second pole feeds an isolated detector, which tells the firmware the contactor state. The detector is not designed yet. The heater must not be powered without it.

The watchdog circuit is not designed yet. The heater must not be powered without it.

The control task makes each pulse in software. A hardware timer must not make the pulses, because a timer keeps running after a firmware crash.

## Protection

| Failure                                           | What stops the heat                             | Needs firmware |
|---------------------------------------------------|-------------------------------------------------|----------------|
| SSR fails on                                      | High-limit thermostat                           | No             |
| SSR fails on, air above 270 °C                    | Contactor, opened by an air limit fault         | Yes            |
| Firmware crashes                                  | Watchdog circuit, contactor                     | No             |
| Contactor welds shut                              | High-limit thermostat, SSR                      | No             |
| Door opens                                        | Door switch 1, contactor                        | No             |
| Electronics overheat                              | Electronics thermostat, contactor               | No             |
| Electronics thermostat closes again after a trip  | Latched firmware fault, safety relay            | Yes            |
| Thermocouple breaks or falls off                  | Firmware fault, contactor                       | Yes            |
| Air thermocouple reads low                        | Second air sensor and heating checks, contactor | Yes            |
| Air thermocouple reads low and firmware misses it | High-limit thermostat                           | No             |
| Short circuit                                     | Main fuse                                       | No             |

The high-limit thermostat prevents a fire. It trips too high to protect components. The firmware limits protect the components.

## Control board connections

These uses come from the [Gaggiuino BlackPill source](https://github.com/Zer0-bit/gaggiuino/blob/release/stm32-blackpill/src/pindef.h) and photos of the board. **Every pin is provisional.** Confirm each one with a multimeter, with the board unplugged.

| Pin        | Gaggiuino use       | Nuflow use                                             |
|------------|---------------------|--------------------------------------------------------|
| PA5        | Thermocouple clock  | Clock, all thermocouple chips                          |
| PB4        | Thermocouple data   | Data, all thermocouple chips                           |
| PA6        | Thermocouple select | Select, air thermocouple (U2)                          |
| PA8        | None listed         | Select, reader `CS_1`                                  |
| PA9        | ESP serial transmit | Select, reader `CS_2`                                  |
| PA10       | ESP serial receive  | Select, reader `CS_3`                                  |
| PA15       | Boiler relay        | Heater SSR                                             |
| PB12       | Steam valve relay   | Watchdog pulse                                         |
| PB13       | Steam boiler relay  | Spare, for a second heater SSR                         |
| PC14       | Brew switch         | Door state, from door switch 2                         |
| PC15       | Steam switch        | Contactor state, from an isolated 120 VAC detector     |
| PB10, PB14 | None listed         | Unused                                                 |
| PB15       | Water sensor        | Unused                                                 |
| PA4, PB1   | None listed         | Unused                                                 |
| PB6, PB7   | I2C to the ADC      | I2C to the encoder and display. PB6 is SCL, PB7 is SDA |
| PB5        | None listed         | START button                                           |
| PB3        | None listed         | STOP button                                            |
| PA0        | Zero-cross input    | Unused                                                 |
| PA1, PC13  | Pump dimmer, valve  | Unused. Hold in the off state                          |
| PA11, PA12 | USB                 | USB                                                    |
| PA13, PA14 | Programming (SWD)   | Programming (SWD)                                      |

- `PB12` and `PB13` probably drive the `R1` and `R2` connector.
- `PA15` probably drives the 2-pin connector beside `J8`. Find it before connecting the SSR.
- `PA15` has a pull-up while the chip resets, so the SSR may turn on briefly. The contactor is open at that time. Measure this, and add a pull-down if it happens.
- START and STOP each connect their pin to GND when pressed. Use pull-ups to 3.3 V.
- The reader runs on 3.3 V only. Its connector is wired in the order printed on the board.
- Keep the reader outside the hot zone and out of the exhaust air.
- Leave the `P` and `3` mains terminals empty. They are not rated for the heater.

## Front panel

The front panel wiring is provisional. The display and adapter work with a Pico 2. They have not been tested with the BlackPill or the encoder.

| Device         | I2C address                       | Supply       | Bus side                            |
|----------------|-----------------------------------|--------------|-------------------------------------|
| Rotary encoder | 0x36                              | 3.3 V        | BlackPill side of the level shifter |
| VFD adapter v4 | 0x38, with JP1-JP3 bridged to GND | 5 V and 18 V | 5 V side of the level shifter       |

- The adapter pulls SDA and SCL up to 5 V. The level shifter separates them from the 3.3 V bus.
- Run the bus at 100 kHz.
- Match adapter wires by signal name. Its J2 pin order differs from the encoder's STEMMA QT connector.
- Leave display pin 15 open.
- Do not close the encoder's A1 address jumper. It selects 0x38, the display's address.
- The lit display and its boost converter draw 0.635 A from 5 V. The two cooling fans add up to 0.2 A. The total estimate is 1.14 A, and the control board supply is rated 2 A.

Check these before relying on the panel:

1. Trace the control board's I2C pull-ups and ADC connections.
2. Run the encoder and display together from the BlackPill.
3. Measure the 5 V supply during a cold start with the relays on.
4. Compare thermocouple readings with the display off, lit and updating.

## Door switch

Two Omron Z-15GQ-B switches sit side by side. The closed door presses both plungers.

| Switch | Contacts   | Circuit                 |
|--------|------------|-------------------------|
| 1      | COM and NO | Contactor coil, 120 VAC |
| 2      | COM and NO | `PC14` to GND           |

- Both circuits are closed only while the door is shut.
- Switch 1 opens the contactor without the firmware.
- Fit a 330 Ω pull-up from `PC14` to 3.3 V. It puts about 10 mA through switch 2.
- An open contact or broken wire on switch 2 reads as an open door.
- If switch 2 gives false door faults, replace it with a gold-contact switch.
- Do not pass heater current through either switch.
- Mount both switches outside the chamber, away from the door gap and exhaust. Check their temperature limit in the data sheet.
- Cover the 120 VAC terminals and ground the bracket.
- Give the door its own hard stop. The plungers must not stop the door.
- Set the bracket so both switches open as soon as the door starts to open.

## Construction rules

- Ground the oven shell, the front and rear panels, the baffle, the electronics tray, the divider, the heat shield, the ledges, the SSR plate, both rear adapter plates, the exhaust grille and the door switch bracket and cover. Mask the powder coat at each ground point.
- Plug the oven into a GFCI-protected outlet.
- Keep mains and low-voltage wires apart. A low-voltage wire that must cross the mains side needs a second sleeve rated 600 V and 200 °C. Tie it at least 10 mm from mains terminals.
- The contactor is not an isolator. Unplug the oven before service.
- Use crimped terminals for mains. Do not rely on solder joints.
- Use strain relief on the power cord.
- Put the thermostat bulb in the air stream near the elements. It must not touch them.
- Keep display and encoder wires away from the chamber wall.
- Keep the 18 V boost converter away from the thermocouple wires.
- Vent fumes outdoors or through a filter.
- Never leave the oven running unattended.

## Checks before connecting the heater

Use USB power for firmware work. **Never connect USB and mains together** unless a USB isolator is in the cable.

Logging during a run needs the isolator. Keep its 5 V output disconnected from the BlackPill, because the control board already supplies 5 V. Check this with a multimeter before the first run.

Use a 60-100 W incandescent lamp in place of the heater. Every check must pass.

| Check                                                               | Pass                                                   |
|---------------------------------------------------------------------|--------------------------------------------------------|
| Ground resistance from the plug to each metal part                  | Under 0.1 Ω                                            |
| Press the emergency stop                                            | Lamp goes off and stays off                            |
| Open the door                                                       | Lamp goes off. Closing it does not restart the run     |
| Halt the firmware with a debugger                                   | Contactor opens within 1 second                        |
| Hold the watchdog pin high, then low                                | Contactor stays open                                   |
| Reset the BlackPill                                                 | Contactor opens                                        |
| Unplug each required thermocouple in turn, in both run types        | Contactor opens and the fault shows                    |
| Bypass the SSR                                                      | Lamp turns on only with the contactor closed           |
| Open the high-limit thermostat circuit                              | Lamp goes off                                          |
| Open the electronics thermostat circuit during a run, then close it | Lamp goes off and stays off until the fault is cleared |

After the heater is connected, bypass the SSR once and confirm that the high-limit thermostat trips near its rated temperature. Use an empty oven, stay beside it, and cut power by hand if the air reaches 320 °C.
