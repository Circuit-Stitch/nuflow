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
| `ui`      | Shows status, reads Start, Stop and profile choice               | Yes             |
| `storage` | Saves the selected profile, tuning values and sensor corrections | Yes             |
| `log`     | Writes CSV lines to USB serial                                   | Yes             |

`profile`, `control` and `safety` have no hardware code. Their unit tests run on a computer.

## Timing

| Task           | Period                                                    |
|----------------|-----------------------------------------------------------|
| Safety check   | 100 ms                                                    |
| Watchdog pulse | Once per completed safety check                           |
| Sensor read    | 250 ms                                                    |
| Control update | 250 ms                                                    |
| SSR window     | 1 s                                                       |
| CSV line       | 1 s                                                       |
| Screen refresh | 200 ms, in short pieces that never delay the safety check |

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

## Screen

One status screen shows the profile, run type, state, elapsed time, temperatures and door state. It has Start and Stop.

A fault replaces the status with the cause and the temperatures at the trip. The user confirms to clear it.

If touch input takes too long to get working, use two push buttons. The Stop control is a convenience. The emergency stop is the safety control.

## Work order

1. One thermocouple and the CSV log on USB power. The oven heating test needs only this.
2. All four thermocouples, checked in ice water and boiling water.
3. `safety`, `profile` and `control` with unit tests on a computer.
4. Outputs and watchdog, with the lamp load.
5. Status screen, Start and Stop.
6. Air control tuning with the empty oven, then with a scrap board.
7. Profiling runs.
