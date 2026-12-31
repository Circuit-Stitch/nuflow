# MVP scope and plan

Nuflow is a tool for assembling Circuit Stitch boards in house. It is not a product. Work stops when the definition of done is met.

A feature belongs in the MVP only if it helps assemble boards sooner, more reliably or more safely. Everything else is in [future.md](future.md). The safety design in [wiring-and-safety.md](wiring-and-safety.md) is not reduced.

## Definition of done

1. All safety systems are built, reviewed and tested, including simulated faults.
2. Temperature measurement is verified.
3. The usable oven area is thermally characterized.
4. A representative assembly, about 170 x 100 mm, stays within the solder paste and component limits.
5. The temperature spread across that assembly is 10 °C or less at peak.
6. Three consecutive runs under representative loading reproduce the validated profile.
7. Real populated prototype boards are reflowed, inspected and electrically tested.
8. Routine use needs no firmware change, manual heater control or continuous tuning.
9. Operating instructions and calibration procedures exist.

Only the first solder alloy is needed for this list. Validate each other alloy before its first use.

## Sample boards

The plan uses two generic board sizes. They stand in for the real boards.

| Board         | Size         | Layers | Sides with parts | Use                                          |
|---------------|--------------|--------|------------------|----------------------------------------------|
| `small_board` | 30 x 80 mm   | 2      | Top              | First reflow runs                            |
| `large_board` | 170 x 100 mm | 4 to 8 | One              | Representative assembly for characterization |

Check the reflow limits of every part before the first run. Some LEDs allow only two reflows and are moisture sensitive.

## Blockers

| Blocker                         | Blocks                                 | Next action                                                                                                    |
|---------------------------------|----------------------------------------|----------------------------------------------------------------------------------------------------------------|
| Oven not inspected              | Sizing of safety parts, all oven work  | Photograph the label, the inside and the wiring when it arrives                                                |
| No high-limit thermostat chosen | Heater power                           | Confirm the Selco CAP-MR-572-B, or find another manual-reset part that trips at 288-300 °C, rated 15 A or more |
| No watchdog circuit             | Heater power                           | Design it, then build it on perfboard                                                                          |
| No contactor state detector     | Heater power                           | Design an isolated 120 VAC detector for `PC15`                                                                 |
| No reviewer for mains wiring    | First mains power                      | Find a qualified person now                                                                                    |
| Control board pins unverified   | Wiring of SSR, watchdog and sensors    | Trace the board with a multimeter, unplugged                                                                   |
| Three board channels missing    | Profiling                              | Finish the thermocouple reader                                                                                 |
| No firmware                     | Everything after the oven heating test | Follow the work order in [firmware.md](firmware.md)                                                            |
| Solder alloy not chosen         | Final profile                          | Choose the paste for the first boards                                                                          |

These are not blockers: the reference board, profiles for the other two alloys, a spare SSR and a 250 x 200 mm even area.

## Shortest path to the first reflow

Tracks A, B and C can run at the same time.

**Track A: oven**

1. Inspect and photograph the Avantco CO-14 when it arrives.
2. Run the [heating test](parts.md#heating-test) before changing it.
3. Buy the safety parts, sized from the oven's label.
4. Add the insulation, baffle and board supports.

**Track B: electronics on USB power**

1. Read one thermocouple with the Adafruit 269. The heating test uses this setup.
2. Trace the control board and confirm the pin map.
3. Build the reader and check all four channels.
4. Run the display and encoder together from the BlackPill.
5. Write the safety, control and logging firmware.
6. Design and build the watchdog circuit.

**Track C: people and materials**

1. Find the qualified reviewer.
2. Choose the solder paste.
3. Prepare a sacrificial `large_board` with parts or equivalent thermal mass.

**Joined work**

1. Wire the mains side with the heater disconnected.
2. Pass the qualified review, then apply power.
3. Pass every safety check with the lamp load.
4. Connect the heater. Test the high-limit thermostat and tune the air control.
5. Characterize the oven and find the recipe.
6. Reflow a scrap board, then `small_board`. Inspect and test it.
7. Complete three consecutive matching runs with the representative assembly.
8. Write the operating instructions. Stop.

## Thermal characterization

| Channel          | Location during profiling                                   |
|------------------|-------------------------------------------------------------|
| Reader 1         | Expected hottest place on the assembly                      |
| Reader 2         | Center of the board                                         |
| Reader 3         | Expected coldest place, or the part with the most mass      |
| Control board U2 | Oven air at board height, fixed in the same place every run |

1. Check all four channels in ice water and boiling water. Correct the boiling point for altitude.
2. Attach the three board beads with Kapton tape, over solder mask or a plastic part body. A bead must not touch copper, solder, another bead or the chassis.
3. Map the oven with a bare `large_board`. Move the beads between runs to cover the center, corners and edges.
4. Run the first recipe with the sacrificial assembly. Move the beads if another place is hotter or colder.
5. Change the air temperatures and times until all three places meet the paste and component limits.
6. Repeat the final recipe three times from the same starting temperature.

Record the ramp rate, soak time, time above melting, peak, cooling rate and spread for each place.

A recipe is valid for boards with similar size and mass. Check a very different board with thermocouples before its first production run.

## Cost and time flags

Get a decision before starting any of these.

| Item                              | Effect                                                                                     |
|-----------------------------------|--------------------------------------------------------------------------------------------|
| Safety parts and electronics tray | Not priced. Likely the largest cost after the oven. Price them after the oven is inspected |
| Oven that fails the heating test  | Needs insulation or extra heaters, a second SSR and a new wiring review                    |
| New control board                 | Adds a design and fabrication cycle. Use only if the pin trace fails                       |
| Even area of 250 x 200 mm         | `large_board` needs less. Do not rework the oven only to reach this size                   |
| Second and third alloy            | Each needs its own profiling runs. Wait for a board that needs it                          |
