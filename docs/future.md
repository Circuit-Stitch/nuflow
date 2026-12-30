# Future enhancements

None of this is part of the [MVP](mvp.md). Start an item only when real assembly work shows a need for it.

| Item                                   | Reason to start it                                                       |
|----------------------------------------|--------------------------------------------------------------------------|
| Reference board for control            | Air control does not repeat well enough between runs                     |
| Estimated board temperature            | Reference board data predicts real boards well                           |
| Board offsets and zone selection       | Many different boards need their own correction                          |
| Second heater SSR                      | Top and bottom need separate control to meet the 10 °C spread            |
| Automatic PID tuning                   | Manual tuning is needed often                                            |
| Second information page on the display | Operators need more readings during a run                                |
| Tracking error graph on the display    | The serial log is not enough. The display must support custom characters |
| On-device profile editor               | Profiles change often                                                    |
| Calibration library                    | Many recipes are in regular use                                          |
| Thermal model, predictive control      | Simple control cannot meet the paste limits                              |
| Automatic board classification         | No known need                                                            |
| Network and companion apps             | No known need                                                            |
| New control board                      | The Gaggiuino board cannot do a required job                             |
| Cosmetic enclosure work                | No known need                                                            |

## Control from the reference board

[ref_zones](../pcb/ref_zones.md) is ordered. Until there is a reason to use it for control, it is an optional repeatability check. Fit it when convenient and log its three zones in place of the board beads.

The earlier design used it as follows:

- The user picks the zone that heats most like the real board.
- Each board design stores two offsets, one for soak and one for peak. An offset is the real board temperature minus the zone temperature.
- The firmware interpolates between the offsets and controls the estimated board temperature.
- Offsets beyond ±20 °C are rejected.
- The estimate must be within 5 °C of the real board at soak and at peak.
- The chosen zone must stay below 250 °C.

The calculated difference between the lightest and heaviest zone is 19%. It is not measured.
