"""Check thermocouple polarity in the finished board file.

Run with KiCad's Python. Starts at the socket holes and follows the copper nets
to the MAX31855 pins. Exits with an error if any channel is reversed.

With the plug opening at the left, the Omega drawing puts minus at the top and
plus at the bottom. MAX31855 pin 2 is T- and pin 3 is T+.
"""
import os
import sys

import pcbnew

b = pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tc_reader/tc_reader.kicad_pcb'))
left = b.GetBoardEdgesBoundingBox().GetLeft()
bad = 0
for n in '123':
    sock = b.FindFootprintByReference('J%s01' % n)
    chip = b.FindFootprintByReference('U%s01' % n)
    signal = [p for p in sock.Pads() if p.GetNumber() != 'MP']
    bracket = [p for p in sock.Pads() if p.GetNumber() == 'MP']
    # The brackets sit nearer the plug than the signal pins.
    opening_left = max(p.GetPosition().x for p in bracket) < min(p.GetPosition().x for p in signal)
    for pad, want in zip(sorted(signal, key=lambda p: p.GetPosition().y), ('2', '3')):
        beads = [f for f in b.GetFootprints() if f.GetReference().startswith('FB')
                 and pad.GetNetname() in [q.GetNetname() for q in f.Pads()]]
        far = [q.GetNetname() for q in beads[0].Pads() if q.GetNetname() != pad.GetNetname()][0]
        pins = [q.GetNumber() for q in chip.Pads() if q.GetNetname() == far]
        ok = opening_left and len(beads) == 1 and pins == [want]
        bad += not ok
        print('%s pad "%s" at (%.2f, %.2f) -> %s -> %s pin %s  %s' % (
            sock.GetReference(), pad.GetNumber(), pcbnew.ToMM(pad.GetPosition().x - left),
            pcbnew.ToMM(pad.GetPosition().y), beads[0].GetReference(), chip.GetReference(), pins,
            'OK' if ok else 'WRONG'))
sys.exit(1 if bad else 0)
