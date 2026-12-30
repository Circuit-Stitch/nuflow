# Firmware

This is an outline. No firmware exists yet.

The project uses PlatformIO with the `blackpill_f411ce` board and the Arduino framework.

## Modules

| Module    | Job                                                     | Hardware access |
|-----------|---------------------------------------------------------|-----------------|
| `sensors` | Reads and checks all four thermocouples                 | Yes             |
| `profile` | Gives the target temperature for the current time       | No              |
| `control` | Turns target and measured temperature into heater power | No              |
| `safety`  | Checks limits, latches faults, allows or blocks heat    | No              |
| `outputs` | Drives the SSR and the watchdog pulse                   | Yes             |
| `ui`      | Draws the screens and reads touch                       | Yes             |
| `storage` | Saves profiles, board offsets and tuning values         | Yes             |

`profile`, `control` and `safety` have no hardware code. Their unit tests run on a computer.

## Timing

| Task           | Period                                                    |
|----------------|-----------------------------------------------------------|
| Safety check   | 100 ms                                                    |
| Watchdog pulse | Once per completed safety check                           |
| Sensor read    | 250 ms                                                    |
| Control update | 250 ms                                                    |
| SSR window     | 1 s                                                       |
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
    Cool --> Idle: board below 50 °C
    Preheat --> Cool: cancel
    Soak --> Cool: cancel
    Reflow --> Cool: cancel
    Preheat --> Fault: any fault
    Soak --> Fault: any fault
    Reflow --> Fault: any fault
    Fault --> Idle: cause cleared and user confirms
```

The contactor is closed only in Preheat, Soak and Reflow. A reset always returns to SelfTest. A run never resumes.

## Control

- The estimated board temperature is the chosen reference zone's temperature plus the saved offset.
- A PID loop follows the profile with the estimated board temperature.
- Feedforward adds the power needed for the planned ramp.
- Heater power falls to zero as the air nears its limit.
- The profile clock waits if the estimate falls more than 10 °C behind.

## Board offsets

Each board design stores its reference zone and two offsets: one for soak and one for peak. The firmware interpolates between them by temperature. Below soak it uses the soak offset. Above peak it uses the peak offset.

An offset is the real board temperature minus the reference zone temperature. A heavy board usually has a negative offset. A thin board can have a positive one.

The firmware rejects offsets beyond ±20 °C. A larger difference needs a slower profile or a reference zone that matches better.

The chosen reference zone must also stay below its 250 °C limit. With SAC305 at a 240 °C peak, the peak offset must be above -10 °C.

### Calibrate a board design

1. Use a bare or reject copy of the board.
2. Tape the calibration thermocouple to an empty, solder-masked area near the middle with Kapton tape.
3. Put the board in its normal place and connect the thermocouple to a multimeter.
4. Select the solder profile and a reference zone, with both offsets at zero. If unsure, choose Light, which should heat fastest.
5. Run it and note both temperatures at the end of soak and at peak. Press Stop if the real board reaches 250 °C.
6. Save the two offsets.
7. Run it again. The estimate must be within 5 °C of the real board at both points.

Calibrate again after a change to the reference board or its clamp, the baffle, the fan, the board position or the solder profile. A design without offsets shows a warning before it starts.

## Faults

Every fault turns the SSR off, stops the watchdog pulse and stays latched.

| Fault              | Starting limit                                                            |
|--------------------|---------------------------------------------------------------------------|
| Board too hot      | Estimate above profile peak + 8 °C, or estimate or reference above 250 °C |
| Air too hot        | 270 °C                                                                    |
| Sensor error       | Open, shorted or invalid for 500 ms                                       |
| Sensors disagree   | Reference hotter than air by 15 °C while heating                          |
| Heating too slowly | Reference rises under 5 °C in 30 s at full power                          |
| Heating too fast   | Reference above 4 °C/s for 2 s                                            |
| Heat while off     | Air rises 10 °C with the SSR commanded off for 30 s                       |
| Run too long       | 12 minutes from start to the end of Reflow                                |
| Contactor mismatch | State differs from the command for 500 ms                                 |
| Door open          | Immediately                                                               |

The other two reference zones are shown on the screen and logged. A sensor error on any thermocouple is a fault.

A reference thermocouple that comes loose reads air temperature. The heating checks do not always catch this, so check the clamps before each session.

The firmware cannot detect plugs in the wrong reader sockets. The reference zones heat too much alike for a reliable check. Match the zone numbers on the two boards.

## Starting profiles

These are typical values. Use the solder paste data sheet when it differs.

| Setting            | SAC305     | Sn63Pb37   | SnBi      |
|--------------------|------------|------------|-----------|
| Melting point      | 217-220 °C | 183 °C     | 138 °C    |
| Preheat ramp       | 1-2 °C/s   | 1-2 °C/s   | 1-2 °C/s  |
| Soak range         | 150-200 °C | 100-150 °C | 90-130 °C |
| Soak time          | 60-120 s   | 60-120 s   | 60-90 s   |
| Time above melting | 45-75 s    | 45-75 s    | 45-75 s   |
| Peak               | 240 °C     | 215 °C     | 168 °C    |
| Fastest cooling    | 4 °C/s     | 4 °C/s     | 4 °C/s    |

## Screens

| Screen   | Contents                                                           |
|----------|--------------------------------------------------------------------|
| Home     | Profile choice, board design, both temperatures, door state, Start |
| Run      | Target and measured curves, stage, time left, large Stop button    |
| Fault    | Cause, temperatures at the trip, what to do                        |
| Settings | Profiles, board offsets, tuning, sensor check                      |

The Stop button is a convenience. The emergency stop is the safety control.

## Work order

1. Display and touch on USB power.
2. All thermocouples, checked in ice water and boiling water.
3. `safety`, `profile` and `control` with unit tests and a simulated oven.
4. Outputs and watchdog, with the lamp load.
5. Tuning with only the reference board in the oven.
6. Offset calibration, then a run with a scrap board.
