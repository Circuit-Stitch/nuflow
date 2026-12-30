# Firmware

This is an outline. No firmware exists yet.

The project uses PlatformIO with the `blackpill_f411ce` board and the Arduino framework.

## Modules

| Module    | Job                                                              | Hardware access |
|-----------|------------------------------------------------------------------|-----------------|
| `sensors` | Reads and checks the thermocouples that the run type needs       | Yes             |
| `profile` | Gives the target temperature for the current time                | No              |
| `control` | Turns target and measured temperature into heater power          | No              |
| `safety`  | Checks limits, latches faults, allows or blocks heat             | No              |
| `outputs` | Drives the SSR and the watchdog pulse                            | Yes             |
| `ui`      | Drives the display, reads the encoder, START and STOP            | Yes             |
| `storage` | Saves the selected profile, tuning values and sensor corrections | Yes             |
| `log`     | Writes CSV lines to USB serial                                   | Yes             |

`profile`, `control` and `safety` have no hardware code. Their unit tests run on a computer.

## Timing

| Task            | Period                                                    |
|-----------------|-----------------------------------------------------------|
| Safety check    | 100 ms                                                    |
| Watchdog pulse  | Once per completed safety check                           |
| Sensor read     | 250 ms                                                    |
| Control update  | 250 ms                                                    |
| SSR window      | 1 s                                                       |
| CSV line        | 1 s                                                       |
| Display refresh | 250 ms, in short pieces that never delay the safety check |
| Encoder read    | 25-50 ms                                                  |

The SSR is on for part of each 1 second window. The control output sets how long.

## States

```mermaid
stateDiagram-v2
    [*] --> SelfTest
    SelfTest --> Idle: pass
    SelfTest --> Fault: fail
    Idle --> Preheat: start
    Preheat --> Soak
    Soak --> Reflow
    Reflow --> Cool
    Cool --> Idle: air below 50 °C
    Preheat --> Cool: cancel
    Soak --> Cool: cancel
    Reflow --> Cool: cancel
    Preheat --> Fault: any fault
    Soak --> Fault: any fault
    Reflow --> Fault: any fault
    Fault --> Idle: cause cleared and user confirms
```

The contactor is closed only in Preheat, Soak and Reflow. A reset always returns to SelfTest. A run never resumes.

## Run types

| Run type   | Reader channels                         | Air sensor on U2 | Use              |
|------------|-----------------------------------------|------------------|------------------|
| Profiling  | Three beads on the sacrificial assembly | Required         | Finding a recipe |
| Production | Channel 1 is a second air sensor        | Required         | Routine assembly |

- Production mode uses one of the reader thermocouples as a second air sensor. It hangs beside the first one. It is a check on the first sensor and does not control the heater.
- A production run starts only if both air sensors read within 5 °C of each other.
- The user selects the run type before Start. The choice returns to Production after each run.

## Control

- A recipe is a list of air temperatures and times.
- A PID loop follows the recipe with the U2 air temperature. The tuning values are set by hand.
- Heater power falls to zero as the air nears its limit.
- The recipe clock waits if the air falls more than 10 °C behind.
- A run starts only when the air is below 50 °C. This gives each run the same starting point.

All alloys use the same profile code. Recipes are compiled in. A serial command changes tuning values and saves them.

The recipe is found by the steps in [mvp.md](mvp.md#thermal-characterization).

## CSV log

`time_s, state, recipe, run_type, setpoint_c, air_c, tc1_c, tc2_c, tc3_c, heater_pct, fault`

Logging during a run needs the USB isolator. See [wiring-and-safety.md](wiring-and-safety.md#checks-before-connecting-the-heater). A lost serial connection never delays the safety check or stops the run.

## Faults

Every fault turns the SSR off, stops the watchdog pulse and stays latched.

| Fault              | Starting limit                                                                                                  |
|--------------------|-----------------------------------------------------------------------------------------------------------------|
| Board too hot      | Profiling: any board bead above 250 °C                                                                          |
| Air too hot        | 270 °C                                                                                                          |
| Air off recipe     | Air above the setpoint by 20 °C for 5 s, before Cool                                                            |
| Sensor error       | Any required sensor open, shorted or invalid for 500 ms                                                         |
| Sensors disagree   | Profiling: a board bead hotter than air by 15 °C while heating. Production: air sensors differ by 20 °C for 2 s |
| Heating too slowly | Air rises under 5 °C in 30 s at full power, when more than 10 °C below the setpoint                             |
| Heating too fast   | Profiling: a board bead above 4 °C/s for 2 s                                                                    |
| Heat while off     | Air rises 10 °C with the SSR commanded off for 30 s                                                             |
| Run too long       | 12 minutes from start to the end of Reflow                                                                      |
| Contactor mismatch | State differs from the command for 500 ms                                                                       |
| Panel lost         | The display or encoder stops answering on I2C during heating                                                    |
| Door open          | Immediately                                                                                                     |

All limits are starting points. Set the final values during tuning.

A loose bead reads close to air temperature. The firmware does not always detect this, so check the beads before each profiling run.

## Starting profiles

These are target board temperatures, not air temperatures. They are typical values. Use the solder paste data sheet when it differs. Validate the first alloy needed, and leave the others disabled until each is validated.

| Setting            | SAC305     | Sn63Pb37   | SnBi      |
|--------------------|------------|------------|-----------|
| Melting point      | 217-220 °C | 183 °C     | 138 °C    |
| Preheat ramp       | 1-2 °C/s   | 1-2 °C/s   | 1-2 °C/s  |
| Soak range         | 150-200 °C | 100-150 °C | 90-130 °C |
| Soak time          | 60-120 s   | 60-120 s   | 60-90 s   |
| Time above melting | 45-75 s    | 45-75 s    | 45-75 s   |
| Peak               | 240 °C     | 215 °C     | 168 °C    |
| Fastest cooling    | 4 °C/s     | 4 °C/s     | 4 °C/s    |

## Front panel

The panel has a 40 x 2 character display, an encoder knob, and START and STOP buttons. It works without a computer. The panel only requests actions. The controller decides whether they are allowed.

| State              | Turn knob                      | Press knob                            | START           | STOP                         |
|--------------------|--------------------------------|---------------------------------------|-----------------|------------------------------|
| Idle               | Browse recipes                 | Confirm the recipe                    | Start, if ready | Cancel the selection         |
| Run type selection | Choose Production or Profiling | Confirm the run type                  | Ignored         | Cancel                       |
| Running            | No action                      | No action                             | Ignored         | Turn heat off and enter Cool |
| Cool               | No action                      | No action                             | Ignored         | Keep heat off                |
| Fault              | No action                      | Clear the fault, if its cause is gone | Ignored         | Keep heat off                |

- Hold the knob for one second in Idle to select the run type.
- Browsing blocks START until a recipe is confirmed.
- START needs a new press after every check passes. A held button does not start a run.
- STOP is a convenience. The emergency stop is the safety control.

### Display layout

Each row is exactly 40 plain ASCII characters. The readings below are examples.

```text
03 SMALL BOARD  SAC305        PROD READY
AIR 026C  CHECK 026C         DOOR CLOSED

03 SMALL BOARD  SOAK       PROFILE 02:15
T1 162C   T2 158C   T3 155C     SPAN 07C

03 SMALL BOARD  REFLOW        PROD 03:42
AIR 238C  SET 245C  CHECK 237C  HEAT 78%

03 SMALL BOARD  COOL          PROD 05:31
AIR 124C  CHECK 122C            HEAT OFF

FAULT   AIR SENSOR OPEN      RUN STOPPED
CHECK U2 PROBE              HEAT CMD OFF
```

- AIR is the U2 sensor. SET is the commanded air temperature. HEAT is the commanded power.
- CHECK is reader channel 1 in Production. It measures air, not the board.
- T1, T2 and T3 are the reader channels in Profiling. SPAN is the hottest minus the coldest.
- When a run cannot start, the reason replaces READY.
- A missing reading shows as dashes.
- A fault replaces the status screen.

### Display driver

- Port the init sequence from `vfd_i2c_test.ino` in the `DOAT/VFD_adapter` project. The brightness byte must follow command `0x28`.
- Row 1 starts at address `0x00`. Row 2 starts at `0x40`.
- Send only the characters that changed, a few at a time. A full redraw with the test sketch takes about 80 ms by calculation.
- Do not clear the display between updates.
- Limit every I2C wait and retry. A stuck bus must not delay the safety check or STOP.
- Block new runs while the display or encoder is missing.

## Work order

1. One thermocouple and the CSV log on USB power. The oven heating test needs only this.
2. All four thermocouples, checked in ice water and boiling water.
3. `safety`, `profile` and `control` with unit tests on a computer.
4. Outputs and watchdog, with the lamp load.
5. Display, encoder, START and STOP.
6. Air control tuning with the empty oven, then with a scrap board.
7. Profiling runs.
