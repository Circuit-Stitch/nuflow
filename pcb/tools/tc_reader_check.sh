#!/bin/sh
# Check the tc_reader project, then export the renders and the OSH Park zip.
# Opens no window. Stops at the first ERC or DRC failure.
set -e
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
cd "$(dirname "$0")/../tc_reader"
T=$(mktemp -d)

$CLI sch erc --severity-all --exit-code-violations -o "$T/erc.rpt" tc_reader.kicad_sch || { cat "$T/erc.rpt"; exit 1; }
# No --refill-zones: this tests the saved copper, which the gerbers use.
$CLI pcb drc --schematic-parity --severity-all --exit-code-violations -o "$T/drc.rpt" tc_reader.kicad_pcb \
  || { cat "$T/drc.rpt"; exit 1; }
cat "$T/erc.rpt" "$T/drc.rpt"
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -B ../tools/tc_reader_polarity.py

$CLI sch export pdf -o renders/tc_reader_schematic.pdf tc_reader.kicad_sch
for side in top bottom; do
  $CLI pcb render --side $side --quality high --use-board-stackup-colors --background opaque --width 1600 --height 2000 --zoom 0.9 \
    -o renders/tc_reader_$side.png tc_reader.kicad_pcb
done
$CLI pcb render --side top --rotate "-40,0,-35" --perspective --quality high --use-board-stackup-colors --background opaque \
  --width 1800 --height 1500 --zoom 0.85 -o renders/tc_reader_angle.png tc_reader.kicad_pcb

$CLI pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.SilkS,B.SilkS,Edge.Cuts \
  --subtract-soldermask --no-netlist -o "$T/g/" tc_reader.kicad_pcb
$CLI pcb export drill --format excellon --excellon-units mm -o "$T/g/" tc_reader.kicad_pcb
# The zip name includes the revision from the board's title block.
REV=$(sed -n 's/^[[:space:]]*(rev "\(.*\)")$/\1/p' tc_reader.kicad_pcb | head -1)
[ -n "$REV" ] || { echo "tc_reader.kicad_pcb has no revision in its title block." >&2; exit 1; }
ZIP=tc_reader_rev${REV}_oshpark.zip
rm -f "gerbers/$ZIP"
(cd "$T/g" && zip -q -X "$ZIP" *) && mv "$T/g/$ZIP" gerbers/
unzip -l "gerbers/$ZIP"
