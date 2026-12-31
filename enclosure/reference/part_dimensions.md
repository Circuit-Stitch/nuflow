# Part dimensions

Sizes of the bought and existing parts for the enclosure model. All values are in mm unless noted. Oven sizes are not here.

| Confidence | Meaning                                                      |
|------------|--------------------------------------------------------------|
| measured   | Seen or counted on the real part or its photos               |
| datasheet  | Printed value from the maker or a seller                     |
| drawing    | Read from a maker drawing, a board file or a CAD file        |
| guess      | Estimated, scaled from a photo, or taken from a similar part |

Only the U5A display was measured by hand. The user measured its board, holes, glass, nub, depth and two tallest rear parts.

## Check these first

1. Lay the U5A display on page 1 of `artwork/panel_template.pdf`. Its lit height, its glass position and CN1 are still estimates.
2. Identify the Gaggiuino board, the encoder board and the boost converter on hand.
3. The standard 60 mm yellow emergency stop plate does not fit the 54 mm strip.
4. The 22 mm buttons need 43 mm behind the panel face. The space behind the strip is unknown.

## Display: Noritake CU40025SCPB-U5A

The U5A is **not** the same size as the W6J. The W6J board is 182 x 33.5 mm with four corner holes. The U5A board is 212 x 44.2 mm with one hole at each end.

No U5A drawing exists. The user measured the values marked "measured" on the module. They are in `measured.json`. The other values come from photos, scaled from the 2.54 mm pitch of CN1, the 1.27 mm pitch of IC1 and the 2 mm pitch of the tube leads.

The 205.2 hole spacing comes from the board width and the edge distances. A tape measure read about 206, within about 0.5. The model centers the glass and the lit area on the board. That position is not measured.

Left, right, top and bottom are as seen from the front with the text upright.

| Item                          | Value                                                         | Source                                                                             | Confidence |
|-------------------------------|---------------------------------------------------------------|------------------------------------------------------------------------------------|------------|
| Board width                   | 212                                                           | Measured                                                                           | measured   |
| Board height                  | 44.2                                                          | Measured                                                                           | measured   |
| Board thickness               | 1.6                                                           | Measured                                                                           | measured   |
| Mounting holes                | 2, one at each end                                            | Photo scale. Clearly visible in the rear photos                                    | measured   |
| Hole diameter                 | 3.2                                                           | Measured                                                                           | measured   |
| Hole center to board end      | 3.4                                                           | 1.8 from the hole edge to the board end, plus the radius                           | measured   |
| Hole center below board top   | 14.1                                                          | 12.5 from the hole top to the board top, plus the radius                           | measured   |
| Hole spacing                  | 205.2 ±0.5                                                    | Board width less two end distances. Tape measure: about 206                        | measured   |
| Character format              | 40 x 2, 5 x 7 dots and underline                              | Photos and bench test                                                              | measured   |
| Width across the characters   | 163                                                           | First character's left edge to the last character's right edge                     | measured   |
| Character pitch               | 4.11                                                          | 163 over 39 pitches and one character                                              | guess      |
| Row pitch                     | 6.7 ±0.5                                                      | Perspective estimate from one photo. The W6J pitch is 6.1                          | guess      |
| Character size                | 2.67 x 5.0 ±0.4                                               | Width is 0.65 of the pitch, from a photo. Height is a photo estimate               | guess      |
| Lit area                      | 163 x 12.4                                                    | Measured width. The height is two rows with underlines, from photos                | guess      |
| Lit area position             | Centered left to right, near mid-height                       | Photos                                                                             | guess      |
| Glass tube                    | 190 x 26.75                                                   | Measured, without the nub                                                          | measured   |
| Glass tube thickness          | 8.0                                                           | No source                                                                          | guess      |
| Tube front above board front  | 15.5                                                          | Front of the glass to the board's front face                                       | measured   |
| Tube lead rows                | 30 apart, 2.0 pitch                                           | Photo scale                                                                        | guess      |
| Glass seal nub                | 3.8 x 6.5                                                     | Hangs below the glass at the bottom center. It is a vacuum seal and is not uniform | measured   |
| Nub center behind glass front | 4.0                                                           | Measured. Keep at least 1.0 free around the nub                                    | measured   |
| CN1 layout                    | 2 x 9, 2.54 pitch, 18 plated holes                            | Photos and adapter v4 footprint                                                    | measured   |
| CN1 hole diameter             | 1.0                                                           | W6J data sheet                                                                     | guess      |
| CN1 center from left end      | 60 ±2                                                         | Photo scale                                                                        | guess      |
| CN1 center above bottom edge  | 5 ±1                                                          | Photo scale                                                                        | guess      |
| Transformer T2 height         | 16.2                                                          | From the board's back face. The tallest rear part                                  | measured   |
| T2 center                     | 117 from the left end, 26.5 below the top, seen from the rear | Photo scale, IMG_5806 and the panorama, ±1.5                                       | guess      |
| T2 size                       | Winding 17 x 17, taped core 6 x 23                            | Photo scale                                                                        | guess      |
| Capacitor C19 height          | 13.3                                                          | From the board's back face                                                         | measured   |
| C19 center                    | 200.5 from the left end, 32 below the top, seen from the rear | Photo scale, IMG_5803 and the panorama, ±1.5                                       | guess      |
| C19 diameter                  | 10                                                            | Photo scale                                                                        | guess      |
| W6J board                     | 182 x 33.5 x 1.6                                              | W6J drawing, sheet DS-805-0000-02 page 17                                          | drawing    |
| W6J holes                     | 4 x 3.5 dia, 175 x 26.5 spacing                               | W6J drawing, sheet DS-805-0000-02 page 17                                          | drawing    |
| W6J tube                      | 165 x 25                                                      | W6J drawing, sheet DS-805-0000-02 page 17                                          | drawing    |
| W6J depth                     | 12.0 max front, 8.5 max rear                                  | W6J drawing, sheet DS-805-0000-02 page 17                                          | drawing    |

## VFD adapter v4

The older `VFD_adapter.step` in the DOAT project is 40 mm long and is not v4. Use `vendor/vfd_adapter_v4.step`.

| Item                        | Value                                      | Source                                            | Confidence |
|-----------------------------|--------------------------------------------|---------------------------------------------------|------------|
| Board                       | 27.33 x 28.03 x 1.6                        | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| Corner radius               | 1.0                                        | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| Mounting holes              | None. The CN1 header holds it              | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| J1 to display               | 2 x 9 header, 2.54 pitch, on the back side | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| J3, J4                      | 1 x 2, 2.54 pitch                          | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| J2 I2C and 5 V              | 1 x 4, 2.54 pitch                          | VFD_adapter.kicad_pcb, footprint and outline data | drawing    |
| Overall height with headers | 18.8                                       | Bounds of the exported STEP                       | drawing    |
| Gap from display board      | 11                                         | Header plus socket. Depends on the header fitted  | guess      |

## Thermocouple reader

| Item                | Value                                          | Source                             | Confidence |
|---------------------|------------------------------------------------|------------------------------------|------------|
| Board               | 51 x 74 x 1.6                                  | tc_reader.kicad_pcb and its README | drawing    |
| Holes               | 4 x 3.2 dia, 43.5 x 66.5 spacing               | tc_reader.kicad_pcb and its README | drawing    |
| Hole center to edge | 3.75                                           | tc_reader.kicad_pcb and its README | drawing    |
| Sockets             | 3 Omega PCC-SMP-K, 20 pitch, on one 74 mm edge | tc_reader.kicad_pcb and its README | drawing    |
| Socket overhang     | 0.5                                            | tc_reader.kicad_pcb and its README | drawing    |
| Height above board  | 6.7 at the sockets                             | tc_reader.kicad_pcb and its README | drawing    |
| Mated plug space    | 21 plus wire bend                              | tc_reader.kicad_pcb and its README | drawing    |

## Gaggiuino control board

The revision on hand is not confirmed. The labels in the Nuflow docs (`P`, `3`, `R1`, `R2`) match version 3. Version 2 is 102 x 92 mm. Published housings warn that board sizes vary between batches.

| Item                      | Value                                           | Source                                                | Confidence |
|---------------------------|-------------------------------------------------|-------------------------------------------------------|------------|
| Version 3 board           | 45 x 100                                        | GaggiaBoard_V3.brd, CoffeeHat repository              | guess      |
| Holes                     | 1 x 3.2 dia (M3), 5 from the top and left edges | GaggiaBoard_V3_top.png, scaled                        | guess      |
| Height above board bottom | 23.1                                            | GaggiaBoard_V3.stl from the board author              | guess      |
| Lead length below board   | 2.9                                             | GaggiaBoard_V3.stl                                    | guess      |
| Mean Well IRM-10-5        | 45.7 x 25.4 x 21.5                              | Mean Well IRM-10 data sheet                           | datasheet  |
| BlackPill board           | 53 x 23                                         | BlackPill outline on the version 3 silkscreen, scaled | guess      |
| BlackPill header rows     | 2 x 20, 2.54 pitch, 15.24 apart                 | GaggiaBoard_V3.brd, CoffeeHat repository              | guess      |

## Encoder and knob

The board on hand is not confirmed. 4991 and 5880 share one outline and hole pattern.

| Item                       | Value                              | Source                                         | Confidence |
|----------------------------|------------------------------------|------------------------------------------------|------------|
| Board                      | 25.4 x 25.4 x 1.57                 | Adafruit 4991 STEP                             | drawing    |
| Holes                      | 4 x 2.5 dia, 20.32 x 20.32 spacing | Adafruit 4991 STEP                             | drawing    |
| Encoder position           | Board center, turned 45°           | Adafruit 4991 STEP                             | drawing    |
| Encoder body               | 12.5 x 13.2 x 6.5                  | Bourns PEC11 data sheet, PEC11-4xxxK-S drawing | datasheet  |
| Bushing                    | M7 x 0.75, 5.0 long                | Bourns PEC11 data sheet, PEC11-4xxxK-S drawing | datasheet  |
| Shaft                      | 6.0 dia, 15 from the body face     | Bourns PEC11 data sheet, PEC11-4xxxK-S drawing | datasheet  |
| Switch travel              | 0.5                                | Bourns PEC11 data sheet, PEC11-4xxxK-S drawing | datasheet  |
| Panel hole                 | 7.2 dia                            | M7 bushing plus clearance                      | guess      |
| Overall depth with encoder | 31.0                               | Adafruit 4991 STEP                             | drawing    |
| Knob                       | 28 dia x 16 high, 6 mm bore        | Chosen for a 54 mm strip. Not a real part      | guess      |

## 18 V boost converter

No record identifies the module on hand.

| Item                 | Value        | Source                                             | Confidence |
|----------------------|--------------|----------------------------------------------------|------------|
| Common XL6009 module | 43 x 21 x 14 | Seller listings. Another listing says 45 x 20 x 14 | guess      |
| Common MT3608 module | 36 x 17 x 7  | Seller listings. Heights range from 6.25 to 14     | guess      |
| Size to allow        | 45 x 21 x 14 | Largest of the two                                 | guess      |

## Level shifter: Adafruit 757

| Item           | Value                                | Source                                          | Confidence |
|----------------|--------------------------------------|-------------------------------------------------|------------|
| Board          | 15.24 x 20.45                        | Adafruit 4-Channel-Level-Shifter-PCB board file | drawing    |
| Pins           | 2 rows of 6, 2.54 pitch, 10.16 apart | Same file                                       | drawing    |
| Mounting holes | None                                 | Same file                                       | drawing    |
| Height         | 3 bare, 12 with headers              | Typical part heights                            | guess      |

## USB isolator: Adafruit 2107

The board file is the original Mini-USB version. The product page describes a later Micro-USB version, so check the holes.

| Item         | Value                                              | Source                                                 | Confidence |
|--------------|----------------------------------------------------|--------------------------------------------------------|------------|
| Overall      | 52 x 30 x 10                                       | Adafruit product page                                  | datasheet  |
| Board        | 45.72 x 30.48                                      | Adafruit-USB-Isolator-PCB board file, original version | drawing    |
| Holes        | 4 x 2.5 dia, 38.1 x 22.86 spacing, 3.81 from edges | Same file                                              | drawing    |
| USB-A socket | Centered on one 30 mm end, overhangs the board     | Same file                                              | drawing    |

## Door switches: Omron Z-15GQ-B

OP is measured from the thread base to the plunger tip at the operating point. The plunger tip is then 38.1 from the centerline of the body mounting holes.

| Item                             | Value                                                       | Source                                                                | Confidence |
|----------------------------------|-------------------------------------------------------------|-----------------------------------------------------------------------|------------|
| Body                             | 49.2 x 17.45 x 24.2                                         | Omron Z data sheet, page 6, Z-15G-B body                              | drawing    |
| Body holes                       | 4.2 dia, 25.4 spacing. The one nearer the plunger is a slot | Omron Z data sheet, page 6, Z-15G-B body                              | drawing    |
| Hole to body end                 | 11.9                                                        | Omron Z data sheet, page 6, Z-15G-B body                              | drawing    |
| Hole centerline to body bottom   | 9.2                                                         | Omron Z data sheet, page 6, Z-15G-B body                              | drawing    |
| Hole centerline to threaded base | 16.3                                                        | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Plunger from far hole            | 23.3 ±0.25 along the body                                   | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Panel thread                     | M12, 0.793 pitch                                            | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Thread length                    | 13.1                                                        | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Thread base                      | 16 dia                                                      | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Plunger                          | 8.35 dia, 11.9 tip radius                                   | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Hex nuts                         | 2, 2 thick, 14 across flats                                 | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Lock nuts                        | 2, 2 thick, 15.6 across flats                               | Omron Z data sheet, page 7, Z-15GQ-B                                  | drawing    |
| Operating position (OP)          | 21.8 ±0.8                                                   | Omron Z data sheet, page 7, Z-15GQ-B                                  | datasheet  |
| Pretravel (PT)                   | 0.4 max                                                     | Omron Z data sheet, page 7, Z-15GQ-B                                  | datasheet  |
| Overtravel (OT)                  | 5.5 min                                                     | Omron Z data sheet, page 7, Z-15GQ-B                                  | datasheet  |
| Movement differential (MD)       | 0.05 max                                                    | Omron Z data sheet, page 7, Z-15GQ-B                                  | datasheet  |
| Operating force                  | 250-350 g                                                   | Omron Z data sheet, page 7, Z-15GQ-B                                  | datasheet  |
| Ambient temperature              | -25 to 80 °C, no icing                                      | Omron Z data sheet and distributor listings, read from search results | datasheet  |
| Panel hole                       | 12.5 dia                                                    | M12 thread plus clearance                                             | guess      |
| Side-by-side pitch               | 25                                                          | Body width plus room for 15.6 nuts and a barrier                      | guess      |
| Terminal screw depth below body  | 4                                                           | Scaled by eye from the drawing                                        | guess      |

## SSR

The BDT part is the BD part with a thermal pad.

| Item                          | Value                                      | Source                                                              | Confidence |
|-------------------------------|--------------------------------------------|---------------------------------------------------------------------|------------|
| SSR body                      | 44.45 x 58.89 x 31.75                      | Schneider SSP1A125BD data sheet, page 5                             | drawing    |
| SSR with cover                | 34.29 deep                                 | Schneider SSP1A125BD data sheet, page 5                             | drawing    |
| SSR mounting                  | 4.9 dia hole and slot, 47.6 spacing        | Schneider SSP1A125BD data sheet, page 5                             | drawing    |
| Load current at 70 °C ambient | 19 A on the SSRHP17, 13.9 A on the SSRHP25 | Schneider SSP1A125BD data sheet, page 6, derating graph read by eye | guess      |
| SSRHP17 heatsink              | 1.7 °C/W                                   | Schneider SSRHP17 data sheet                                        | datasheet  |
| SSRHP25 heatsink              | 2.5 °C/W                                   | Schneider SSRHP25 product page                                      | datasheet  |

The derating graph is in the BD data sheet. No separate graph was found for the BDT. The two heatsinks are only references for the graph. The model does not use them.

The model bolts the SSR to an aluminum plate with two finned blocks. It does not use the SSP1HP08 heatsink. No part is chosen for the blocks.

## Contactor: Finder 66.82.8.120.4300

It has two normally open poles and no auxiliary contact. The insulation between the poles is basic insulation, 2500 VAC. The last group of the number sets the contacts: 4 is AgSnO2 and 3 is normally open. A 0 in place of the 4 is AgCdO, which the data sheet allows only for ATEX versions. Older listings use 66.82.8.120.0300. No stock listing was found for the 4300. The ABB DP30C2P-1 is 62 deep and does not fit under the heat shield.

| Item                                 | Value                              | Source                              | Confidence |
|--------------------------------------|------------------------------------|-------------------------------------|------------|
| Contacts                             | 2 NO, 30 A at 250 VAC, AC1         | Finder 66 series data sheet         | datasheet  |
| Coil                                 | 120 VAC, about 30 mA               | Finder 66 series data sheet         | datasheet  |
| Body                                 | 51.5 x 33.5 x 31                   | Finder 66 series data sheet         | drawing    |
| Depth with tabs                      | 40.8                               | Finder 66 series data sheet         | drawing    |
| Flange length and hole pitch         | 68.5 and 59.5                      | Finder 66 series data sheet         | drawing    |
| Flange hole diameter                 | 4.5                                | Not read                            | guess      |
| Coil to contacts                     | Reinforced, 4000 VAC               | Finder 66 series data sheet         | datasheet  |
| Open contacts                        | Micro-disconnection only, 1500 VAC | Finder 66 series data sheet         | datasheet  |
| Version with a gap of 1.5 mm or more | DC coil only                       | Finder 66 series data sheet, page 6 | datasheet  |
| Smallest contact load                | 1000 mW, 10 V, 10 mA               | Finder 66 series data sheet         | datasheet  |

## Bay fans: Noctua NF-A4x20 5V

| Item                    | Value                 | Source                           | Confidence |
|-------------------------|-----------------------|----------------------------------|------------|
| Frame                   | 40 x 40 x 20          | Noctua specification             | datasheet  |
| Hole pitch              | 32                    | Noctua specification             | datasheet  |
| Current                 | 0.1 A at 5 V, highest | Noctua specification             | datasheet  |
| Free air flow           | 9.4 m³/h              | Noctua specification             | datasheet  |
| Highest air temperature | 70 °C                 | Published for the PWM model only | guess      |

## Flat-head panel screws and nuts

| Item                      | Value                                      | Source               | Confidence |
|---------------------------|--------------------------------------------|----------------------|------------|
| M3 ISO 10642 head         | 6.72 sharp diameter, 1.86 deep, 90 degrees | ISO 10642 size table | datasheet  |
| Hex socket                | 2.0 across flats                           | ISO 10642 size table | datasheet  |
| PEM S-M3-1 hole           | 4.22                                       | PEM listing          | datasheet  |
| PEM S-M3-1 center to edge | 4.8, least                                 | PEM listing          | datasheet  |

## Emergency stop, 22 mm

No part is chosen. The model uses a 30 mm head, so that the text on the ring shows. The Schneider ZB4BS834 head has that size: 30 mm, red, turn to release. Its projection is not confirmed, so the model keeps the 39.5 mm of the 40 mm head. The table gives the XB4BS8442 sizes. The standard yellow plate is 60 mm across. It is taller than the 54 mm strip, so the panel needs a smaller ring or a printed one.

| Item                    | Value        | Source                                 | Confidence |
|-------------------------|--------------|----------------------------------------|------------|
| Head                    | 40 dia       | Schneider XB4BS8442 data sheet, page 6 | drawing    |
| Head projection         | 39.5         | Schneider XB4BS8442 data sheet, page 6 | drawing    |
| Depth behind panel face | 43           | Schneider XB4BS8442 data sheet, page 6 | drawing    |
| Body height             | 46.5         | Schneider XB4BS8442 data sheet, page 6 | drawing    |
| Panel hole              | 22.5 dia     | Same data sheet                        | datasheet  |
| Panel thickness         | 1-6          | Schneider XB4BS8442 data sheet, page 6 | drawing    |
| Standard yellow plate   | 60 dia       | Schneider ZBY9330 seller listings      | datasheet  |
| Yellow ring to model    | 50 dia x 1.5 | Fits the 54 strip                      | guess      |

## START and STOP buttons

No parts are chosen. A 16 mm button would need less depth and height.

| Item                    | Value                           | Source                                                    | Confidence |
|-------------------------|---------------------------------|-----------------------------------------------------------|------------|
| Head                    | 29 dia                          | Scaled by eye. The body width is 30                       | guess      |
| Head projection         | 9                               | Schneider XB4BA31 data sheet, page 4                      | drawing    |
| Depth behind panel face | 43                              | Schneider XB4BA31 data sheet, page 4                      | drawing    |
| Body                    | 30 x 46.5                       | Schneider XB4BA31 data sheet, page 4                      | drawing    |
| Panel hole              | 22.5 dia                        | Same hole as the XB4 emergency stop                       | datasheet  |
| Smallest pitch          | 30 across, 45 or 40 up and down | XB4 data sheet: 32 or 30 minimum across by mounting style | guess      |
| 16 mm alternative       | 16.2 hole, 18 head, 30 deep     | Typical metal momentary button                            | guess      |

## Main breaker, 15 A

No part is chosen. TE W58-XB1A4A-15 is a common push-to-reset breaker.

| Item                  | Value                 | Source                            | Confidence |
|-----------------------|-----------------------|-----------------------------------|------------|
| Body                  | 34.93 x 34.93 x 16.76 | TE W58 catalog 1308242, pages 2-3 | drawing    |
| Terminals behind body | 11.2                  | TE W58 catalog 1308242, pages 2-3 | drawing    |
| Bushing               | 7/16-28, 12.7 long    | TE W58 catalog 1308242, pages 2-3 | drawing    |
| Panel hole            | 11.2-11.4 dia         | TE W58 catalog 1308242, pages 2-3 | drawing    |
| Button projection     | 7.1 max when tripped  | TE W58 catalog 1308242, pages 2-3 | drawing    |

## Control and fan fuse holders

No part is chosen. Bussmann HTB holders take 1/4 x 1-1/4 inch fuses.

| Item               | Value    | Source                                                     | Confidence |
|--------------------|----------|------------------------------------------------------------|------------|
| Panel hole         | 12.7 dia | Typical for this type. The data sheet drawing was not read | guess      |
| Overall length     | 43       | Seller listing for HTB-62I-R                               | guess      |
| Depth behind panel | 38       | Overall length less the cap                                | guess      |
| Cap                | 16 dia   | Typical                                                    | guess      |
| Panel thickness    | 7.6 max  | Eaton HTB data sheet, HTB-2 and HTB-6 bodies               | datasheet  |

## Safety relay

No part is chosen. An Omron G2R-1-S on a P2RFZ-05-E DIN socket is one option.

| Item              | Value          | Source                                          | Confidence |
|-------------------|----------------|-------------------------------------------------|------------|
| Socket            | 15.5 x 79 x 61 | RS listing. Another listing says 16 x 82.5 x 61 | datasheet  |
| Height with relay | 65             | Estimate                                        | guess      |
| Mounting          | 35 mm DIN rail | Same listing                                    | datasheet  |

## High-limit thermostat

`docs/parts.md` says no part was found. Selco CAP-MR-572-B is a candidate. It is a manual-reset part that trips at 572 ±18 °F (300 ±10 °C) and is rated 20 A resistive at 120 VAC. Its tolerance goes past the 288-300 °C target. Check stock and the supplier.

| Item               | Value                                  | Source                           | Confidence |
|--------------------|----------------------------------------|----------------------------------|------------|
| Body               | 34 x 50 face                           | Selco CAP-MR data sheet, page 49 | drawing    |
| Depth              | 59.2 with the reset knob and terminals | Selco CAP-MR data sheet, page 49 | drawing    |
| Reset bushing      | M10 x 1                                | Selco CAP-MR data sheet, page 49 | drawing    |
| Panel hole         | 10.5 dia                               | M10 plus clearance               | guess      |
| Capillary          | 914 long (36 in)                       | Selco CAP-MR data sheet, page 49 | datasheet  |
| Bulb               | 4.8 dia x 76 long (0.19 x 3.0 in)      | Selco CAP-MR data sheet, page 49 | datasheet  |
| Capillary diameter | 1.5                                    | Typical                          | guess      |

## Electronics thermostat, 70 °C

The thermostat must reset itself, because nobody can reach it under the heat shield. Honeywell 2455R 82-195 L70C is a candidate. Its bracket and terminals are not confirmed.

| Item                | Value                            | Source                                                    | Confidence |
|---------------------|----------------------------------|-----------------------------------------------------------|------------|
| Body                | 16.0 dia                         | Honeywell commercial thermostat data sheet, page 5, 2455R | drawing    |
| Height to terminals | 11.9                             | Honeywell commercial thermostat data sheet, page 5, 2455R | drawing    |
| Opens and closes    | 70 °C and 55 °C, automatic reset | Distributor listing                                       | guess      |
| Contacts            | Normally closed, 15 A at 240 VAC | Distributor listing                                       | guess      |
| Bracket holes       | 2 x 3.5 dia, 23.8 spacing        | Common half-inch thermostat bracket                       | guess      |
| Bracket length      | 31                               | Estimate                                                  | guess      |

## Main switch and power cord

No parts are chosen. A fixed 12 or 14 AWG cord with a strain relief avoids an inlet. A common C14 inlet is rated 15 A in the U.S. and leaves no margin above the 12 A oven.

| Item                 | Value                          | Source                               | Confidence |
|----------------------|--------------------------------|--------------------------------------|------------|
| Switch cutout        | 22 x 30                        | Typical 20 A, two-pole rocker        | guess      |
| Switch bezel         | 25 x 32                        | Same                                 | guess      |
| Switch depth         | 35 with terminals              | Same                                 | guess      |
| Strain relief hole   | 22.2 dia, 19.6 across the flat | Heyco SR 7W-2 catalog page, 14/3 SJT | datasheet  |
| Strain relief length | 19.1                           | Same                                 | datasheet  |
| Cord                 | 9.4 dia                        | Heyco chart, 14/3 SJT                | datasheet  |
| Oven cord            | Gauge and diameter unknown     | Oven not in hand                     | guess      |

## Sample boards for the oven

These are generic sizes, not real designs. `internals.py` draws the board and its parts.

| Item        | Value           | Source               | Confidence |
|-------------|-----------------|----------------------|------------|
| large_board | 170 x 100 x 1.6 | Chosen for the model | guess      |
| small_board | 30 x 80 x 1.6   | Chosen for the model | guess      |

## Model files

Files in `../vendor`:

| File                         | Contents                         | Origin                                                |
|------------------------------|----------------------------------|-------------------------------------------------------|
| `adafruit_4991_encoder.step` | Encoder board with encoder       | Adafruit CAD repository, MIT license                  |
| `adafruit_5880_encoder.step` | Newer encoder board with encoder | Adafruit CAD repository, MIT license                  |
| `gaggiaboard_v3.stl`         | Control board, version 3         | Board author, `banoz.github.io` repository, Unlicense |
| `vfd_adapter_v4.step`        | Adapter v4                       | Exported with `kicad-cli` from its KiCad project      |
| `tc_reader.step`             | Thermocouple reader              | Exported with `kicad-cli` from this project           |

No STEP files were searched for on the Omron, Schneider, ABB, TE, Selco or Honeywell sites. Model them from the tables.

## Links

- [Omron Z data sheet](https://www.farnell.com/datasheets/13817.pdf)
- [Schneider SSP1A125BD](https://www.ottofischer.ch/pim/3a6703eb-34e1-44c0-a216-4b497e8126df/SSP1A125BD.pdf)
- [Schneider SSRHP17](https://www.farnell.com/datasheets/2815086.pdf)
- [Schneider SSRHP25](https://www.se.com/us/en/product/SSRHP25)
- [Finder 66 series](https://cdn.findernet.com/app/uploads/S66EN.pdf)
- [Honeywell 70 °C thermostat listing](https://ie.rs-online.com/web/p/thermostatic-switches/0339308A)
- [Schneider XB4BS8442](https://assets.cef.co.uk/downloads/pdg/schneider_xb4bs8442_datasheet/schneider_xb4bs8442_datasheet.pdf)
- [Schneider XB4BA31](https://cdn.yesss.co.uk/documents/2103938_03_XB4BA31_Datasheet_f2809642f659c8aa22d980edb5e43771.pdf)
- [TE W58 breaker](https://zoro.com/static/cms/enhanced_pdf/Waldom%20Electronics_ENGxxDSxx1308242xxW58xx0510xxa25a83.pdf)
- [Selco CAP-MR](https://assets.rs-online.com/v1698802674/Datasheets/b9a5afab1a34b38339bfd43305d9a893.pdf)
- [Honeywell thermostats](https://static.chipdip.ru/lib/441/DOC012441933.pdf)
- [Bourns PEC11](https://led.det.polito.it/datasheet/encoder_PEC11.pdf)
- [Mean Well IRM-10](https://www.meanwell.com/Upload/PDF/IRM-10/IRM-10-SPEC.PDF)
- [Heyco strain reliefs](https://www.heyco.com/?p=123466)
- [Omron relay socket](https://uk.rs-online.com/web/p/relay-sockets/1962321)
- [GaggiaBoard files](https://github.com/banoz/CoffeeHat)
- [Adafruit CAD parts](https://github.com/adafruit/Adafruit_CAD_Parts)
- [Adafruit 757 board file](https://github.com/adafruit/4-Channel-Level-Shifter-PCB)
- [Adafruit 2107 board file](https://github.com/adafruit/Adafruit-USB-Isolator-PCB)
