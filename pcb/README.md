# Circuit boards

All boards are designed and pass the KiCad electrical and design rule checks. Revision 1 of `ref_zones` was ordered on 2026-12-30. No board is built or tested.

| Project                          | Layers | Size       | Job                                                                                         | OSH Park, three copies |
|----------------------------------|--------|------------|---------------------------------------------------------------------------------------------|------------------------|
| [ref_zones](ref_zones.md)        | 2      | 46 x 53 mm | Optional reference board with three zones, inside the oven. Two copies are bolted together. | $18.85                 |
| [tc_reader](tc_reader/README.md) | 2      | 51 x 74 mm | Reads three thermocouples: on the board during profiling, one in the air during production  | $29.25                 |
| [ref_2l](ref_boards.md)          | 2      | 30 x 30 mm | Earlier design, not used                                                                    | $6.98                  |
| [ref_4l](ref_boards.md)          | 4      | 30 x 30 mm | Earlier design, not used                                                                    | $13.95                 |
| [ref_6l](ref_boards.md)          | 6      | 30 x 30 mm | Earlier design, not used                                                                    | $20.93                 |

The `ref_zones` price is from the OSH Park invoice. The other prices are calculated from the listed rates of $5, $10 and $15 per square inch. `ref_zones` uses the 2 oz, 0.8 mm service at $5. Each project has a zip file for OSH Park in its `gerbers` folder.

Order `tc_reader` next. First, check that a thermocouple plug fits the socket.
