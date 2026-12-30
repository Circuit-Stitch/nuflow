"""Build the tc_reader KiCad project: libraries, schematic, board and parts list.

Run with KiCad's Python. It opens no window:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tc_reader_build.py

This script is the source of the design. It overwrites the project files, so
manual edits made in KiCad are lost on the next run. tc_reader_check.sh runs
the checks and exports the renders and the gerbers.

All sizes are in mm. Board coordinates start at the top left board corner.
"""
import csv
import json
import os
import re
import subprocess
import uuid

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '../tc_reader'))
KICAD = '/Applications/KiCad/KiCad.app/Contents/'
SHARED = KICAD + 'SharedSupport/'
CLI = KICAD + 'MacOS/kicad-cli'
NAME = 'tc_reader'
REV = '1'
DATE = '2026-12-30'

NS = uuid.UUID('5f0b5f0e-5d0c-4c39-9d7e-7c0aeed0c001')


def uid(name):
    """Return a UUID that depends only on the name, so rebuilds keep links."""
    return str(uuid.uuid5(NS, name))


# ------------------------------------------------------------------- design

CHANNELS = ['1', '2', '3']             # Top to bottom. Same numbers as the ref_zones zones.
ZONES = {'1': 'LIGHT', '2': 'MEDIUM', '3': 'HEAVY'}
PITCH = 20.0                           # The SMPW plug is 16.8 wide.
W, H = 51.0, 74.0
CY = {'1': 17.0, '2': 37.0, '3': 57.0}

# Parts: key -> (value, manufacturer, MPN, DigiKey number, description, footprint)
# A blank DigiKey number means that it was not confirmed.
PARTS = {
    'socket': ('PCC-SMP-K', 'Omega', 'PCC-SMP-K-5', '5880-PCC-SMP-K-5-ND',
               'Miniature type K thermocouple socket, board mount, horizontal. Pack of 5',
               'tc_reader:Omega_PCC-SMP_Horizontal'),
    'adc': ('MAX31855KASA+', 'Analog Devices Inc./Maxim Integrated', 'MAX31855KASA+', 'MAX31855KASA+-ND',
            'Type K thermocouple to digital converter, SOIC-8', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'),
    'bead': ('470R@100MHz', 'Murata Electronics', 'BLM21AG471SN1D', '490-1039-1-ND',
             'Ferrite bead 470 ohm at 100 MHz, 0805', 'Inductor_SMD:L_0805_2012Metric'),
    'c10n': ('10nF', 'Samsung Electro-Mechanics', 'CL21B103KBANNNC', '1276-1015-1-ND',
             '10 nF 50 V X7R 0805', 'Capacitor_SMD:C_0805_2012Metric'),
    'c100n': ('100nF', 'Samsung Electro-Mechanics', 'CL21B104KBCNNNC', '1276-1003-1-ND',
              '100 nF 50 V X7R 0805', 'Capacitor_SMD:C_0805_2012Metric'),
    'c10u': ('10uF', 'YAGEO', 'CC0805KRX5R7BB106', '311-3502-1-ND',
             '10 uF 16 V X5R 0805', 'Capacitor_SMD:C_0805_2012Metric'),
    'r10k': ('10k', 'YAGEO', 'RC0805FR-0710KL', '311-10.0KCRCT-ND',
             '10k 1% 0805', 'Resistor_SMD:R_0805_2012Metric'),
    'jst': ('B7B-PH-K-S', 'JST Sales America Inc.', 'B7B-PH-K-S', '455-1709-ND',
            'JST PH header, 7 pins, 2.0 mm, vertical', 'Connector_JST:JST_PH_B7B-PH-K_1x07_P2.00mm_Vertical'),
    'hole': ('M3', '', '', '', '', 'MountingHole:MountingHole_3.2mm_M3'),
}

J1_PINS = {'1': '+3V3', '2': 'GND', '3': 'SCK', '4': 'DO', '5': 'CS_1', '6': 'CS_2', '7': 'CS_3'}

# ref -> (part key, symbol, {pad: net})
DESIGN = {
    'J1': ('jst', 'Connector_Generic:Conn_01x07', J1_PINS),
    'C1': ('c10u', 'Device:C', {'1': '+3V3', '2': 'GND'}),
}
for ch in CHANNELS:
    n = ch[0]
    DESIGN['J%s01' % n] = ('socket', 'tc_reader:PCC-SMP', {'+': 'IN+_' + ch, '-': 'IN-_' + ch, 'MP': 'GND'})
    DESIGN['FB%s01' % n] = ('bead', 'Device:FerriteBead', {'1': 'IN+_' + ch, '2': 'T+_' + ch})
    DESIGN['FB%s02' % n] = ('bead', 'Device:FerriteBead', {'1': 'IN-_' + ch, '2': 'T-_' + ch})
    DESIGN['C%s01' % n] = ('c10n', 'Device:C_Small', {'1': 'T+_' + ch, '2': 'T-_' + ch})
    DESIGN['C%s02' % n] = ('c100n', 'Device:C', {'1': '+3V3', '2': 'GND'})
    DESIGN['U%s01' % n] = ('adc', 'Sensor_Temperature:MAX31855KASA', {
        '1': 'GND', '2': 'T-_' + ch, '3': 'T+_' + ch, '4': '+3V3',
        '5': 'SCK', '6': 'CS_' + ch, '7': 'DO', '8': 'NC'})
    DESIGN['R%s01' % n] = ('r10k', 'Device:R', {'1': '+3V3', '2': 'CS_' + ch})
for i in range(1, 5):
    DESIGN['H%d' % i] = ('hole', 'Mechanical:MountingHole', {})


# ---------------------------------------------------------------- libraries

def write_libs():
    """Write the PCC-SMP symbol, footprint and the project library tables."""
    eff = '(effects (font (size 1.27 1.27))%s)'

    def prop(k, v, x, y, hide=False):
        return '(property "%s" "%s" (at %g %g 0) %s)' % (k, v, x, y, eff % (' (hide yes)' if hide else ''))

    desc = 'Omega PCC-SMP miniature thermocouple socket, horizontal'
    sym = ['(kicad_symbol_lib (version 20241209) (generator "tc_reader_build") (generator_version "9.0")',
           '(symbol "PCC-SMP" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           prop('Reference', 'J', 0, 6.35), prop('Value', 'PCC-SMP', 0, -10.16),
           prop('Footprint', 'tc_reader:Omega_PCC-SMP_Horizontal', 0, 0, True),
           prop('Datasheet', 'https://assets.omega.com/spec/PCC-OST-SMP_spec.pdf', 0, 0, True),
           prop('Description', desc, 0, 0, True),
           '(symbol "PCC-SMP_0_1" (rectangle (start -7.62 5.08) (end 5.08 -5.08) '
           '(stroke (width 0.254) (type default)) (fill (type background)))',
           '(rectangle (start -7.62 3.302) (end -3.81 1.778) (stroke (width 0) (type default)) (fill (type none)))',
           '(rectangle (start -7.62 -1.524) (end -3.81 -3.556) (stroke (width 0) (type default)) (fill (type none))))',
           '(symbol "PCC-SMP_1_1"']
    for num, name, x, y, ang in (('+', '+', 7.62, 2.54, 180), ('-', '-', 7.62, -2.54, 180),
                                 ('MP', 'MP', 0, -7.62, 90)):
        sym.append('(pin passive line (at %g %g %d) (length 2.54) (name "%s" %s) (number "%s" %s))'
                   % (x, y, ang, name, eff % '', num, eff % ''))
    sym.append(') (embedded_fonts no)))')
    open(PROJ + '/lib/tc_reader.kicad_sym', 'w').write('\n'.join(sym) + '\n')

    # Origin: midpoint of the two signal pins. The plug opening faces -X.
    f = ['(footprint "Omega_PCC-SMP_Horizontal" (version 20241229) (generator "tc_reader_build") (layer "F.Cu")',
         '(descr "Omega PCC-SMP miniature thermocouple socket, horizontal. Plug opening faces -X")',
         '(tags "thermocouple socket PCC-SMP")', '(attr through_hole)']

    def fprop(k, v, y, layer, hide=False):
        return ('(property "%s" "%s" (at -9 %g 0) (layer "%s")%s (effects (font (size 1 1) (thickness 0.15))))'
                % (k, v, y, layer, ' (hide yes)' if hide else ''))
    f += [fprop('Reference', 'REF**', 0, 'F.SilkS'), fprop('Value', 'PCC-SMP', 3, 'F.Fab')]

    def rect(x0, y0, x1, y1, layer, w):
        return ('(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))'
                % (x0, y0, x1, y1, w, layer))

    def line(x0, y0, x1, y1, layer, w):
        return ('(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))'
                % (x0, y0, x1, y1, w, layer))

    def text(s, x, y, layer, size=1.0):
        return ('(fp_text user "%s" (at %g %g 0) (layer "%s") (effects (font (size %g %g) (thickness %g))))'
                % (s, x, y, layer, size, size, size * 0.15))
    f += [rect(-18.3, -7.75, -2.3, 7.75, 'F.Fab', 0.1),        # nylon body
          rect(-14.3, -8.05, -12.7, 8.05, 'F.Fab', 0.1),       # bracket
          rect(-2.3, -7.05, 2.5, -1.7, 'F.Fab', 0.1),          # minus terminal
          rect(-2.3, 1.7, 2.5, 7.05, 'F.Fab', 0.1),            # plus terminal
          text('-', 0.4, -4.2, 'F.Fab'), text('+', 0.4, 4.2, 'F.Fab'),
          text('${REFERENCE}', -9, -3, 'F.Fab')]
    for s in (-1, 1):                                          # body outline between the pads
        f += [line(-11.7, s * 7.9, -2.2, s * 7.9, 'F.SilkS', 0.15),
              line(-2.2, s * 7.9, -2.2, s * 7.5, 'F.SilkS', 0.15)]
    f += [line(-2.2, -5.4, -2.2, 5.4, 'F.SilkS', 0.15)]
    c = [(-18.55, -8.3), (-15.2, -8.3), (-15.2, -9.55), (-11.8, -9.55), (-11.8, -8.5), (2.75, -8.5),
         (2.75, 8.5), (-11.8, 8.5), (-11.8, 9.55), (-15.2, 9.55), (-15.2, 8.3), (-18.55, 8.3)]
    for a, b in zip(c, c[1:] + c[:1]):
        f.append(line(*a, *b, 'F.CrtYd', 0.05))
    for num, x, y, shape in (('-', 0, -6.85, 'circle'), ('+', 0, 6.85, 'rect'),
                             ('MP', -13.5, -7.85, 'circle'), ('MP', -13.5, 7.85, 'circle')):
        f.append('(pad "%s" thru_hole %s (at %g %g) (size 2.8 2.8) (drill 1.78) (layers "*.Cu" "*.Mask")%s)'
                 % (num, shape, x, y, ' (thermal_bridge_width 0.6)' if num == 'MP' else ''))
    f += ['(embedded_fonts no)',
          '(model "${KIPRJMOD}/lib/3d/PCC-SMP-K.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))',
          ')']
    d = PROJ + '/lib/tc_reader.pretty/'
    open(d + 'Omega_PCC-SMP_Horizontal.kicad_mod', 'w').write('\n'.join(f) + '\n')

    open(PROJ + '/fp-lib-table', 'w').write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "tc_reader")(type "KiCad")'
        '(uri "${KIPRJMOD}/lib/tc_reader.pretty")(options "")(descr "Parts for this board"))\n'
        '  (lib (name "nuflow")(type "KiCad")(uri "${KIPRJMOD}/../lib/nuflow.pretty")(options "")'
        '(descr "Nuflow footprints"))\n)\n')
    open(PROJ + '/sym-lib-table', 'w').write(
        '(sym_lib_table\n  (version 7)\n  (lib (name "tc_reader")(type "KiCad")'
        '(uri "${KIPRJMOD}/lib/tc_reader.kicad_sym")(options "")(descr "Parts for this board"))\n)\n')
    # Convert to the current file format, with the formatting that KiCad writes.
    subprocess.check_call([CLI, 'sym', 'upgrade', '--force', PROJ + '/lib/tc_reader.kicad_sym'])
    subprocess.check_call([CLI, 'fp', 'upgrade', '--force', d])


# ---------------------------------------------------------------- schematic

def block(s, start):
    """Return the balanced s-expression that starts at s[start]."""
    depth, j = 0, start
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                j += 2 if s[j] == '\\' else 1
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return s[start:j + 1]
        j += 1


class Schematic:
    """A one-sheet schematic writer with explicit symbol positions and wires."""

    def __init__(self):
        self.items = []
        self.symbols = {}
        self.n = 0
        self.root = uid('root sheet')

    def lib_symbol(self, lib_id):
        if lib_id not in self.symbols:
            nick, name = lib_id.split(':')
            path = (PROJ + '/lib/tc_reader.kicad_sym' if nick == 'tc_reader'
                    else SHARED + 'symbols/%s.kicad_sym' % nick)
            text = open(path).read()
            m = re.search(r'\n\t\(symbol "%s"\s' % re.escape(name), text)
            b = block(text, m.start() + 2)
            self.symbols[lib_id] = b.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1)
        return self.symbols[lib_id]

    def nid(self, kind):
        self.n += 1
        return uid('%s %d' % (kind, self.n))

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.items.append('(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s"))'
                              % (*a, *b, self.nid('wire')))

    def junction(self, x, y):
        self.items.append('(junction (at %g %g) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (x, y, self.nid('j')))

    def label(self, net, x, y, ang=0, shape='input'):
        self.items.append('(global_label "%s" (shape %s) (at %g %g %d) (effects (font (size 1.27 1.27)) '
                          '(justify %s)) (uuid "%s"))'
                          % (net, shape, x, y, ang, 'right' if ang == 180 else 'left', self.nid('label')))

    def netname(self, net, x, y):
        self.items.append('(label "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) (justify left bottom)) '
                          '(uuid "%s"))' % (net, x, y, self.nid('label')))

    def text(self, s, x, y, size=1.27, bold=False):
        self.items.append('(text "%s" (exclude_from_sim no) (at %g %g 0) (effects (font (size %g %g)%s) '
                          '(justify left top)) (uuid "%s"))'
                          % (s.replace('\n', '\\n'), x, y, size, size, ' (bold yes)' if bold else '',
                             self.nid('text')))

    def power(self, net, x, y):
        self.n += 1
        lib = 'power:' + net
        dy = 5.08 if net == 'GND' else -3.81
        self.symbol(lib, '#%s%02d' % ('FLG' if net == 'PWR_FLAG' else 'PWR', self.n), net, x, y, 0,
                    value_at=(x, y + dy), hide_ref=True)

    def symbol(self, lib_id, ref, value, x, y, rot, ref_at=None, value_at=None, just=None,
               fields=None, footprint='', hide_ref=False):
        body = self.lib_symbol(lib_id)
        pins = sorted(set(re.findall(r'\(number "([^"]*)"', body)))

        def prop(k, v, at, hide):
            j = ' (justify %s)' % just if just else ''
            # KiCad draws a field at its own angle plus the symbol's angle.
            a = 90 if rot in (90, 270) else 0
            return ('(property "%s" "%s" (at %g %g %d)%s (effects (font (size 1.27 1.27))%s))'
                    % (k, v, *at, a, ' (hide yes)' if hide else '', j))
        ds = re.search(r'\(property "Datasheet" "((?:[^"\\]|\\.)*)"', body).group(1)
        de = re.search(r'\(property "Description" "((?:[^"\\]|\\.)*)"', body).group(1)
        if ref in DESIGN:
            de = PARTS[DESIGN[ref][0]][4] or de
            LIB_FIELDS[ref] = {'Datasheet': ds, 'Description': de}
        hole = lib_id.startswith('Mechanical')
        out = ['(symbol (lib_id "%s") (at %g %g %d) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) '
               '(dnp no) (uuid "%s")' % (lib_id, x, y, rot, 'no' if hole or ref[0] == '#' else 'yes', uid('sym ' + ref)),
               prop('Reference', ref, ref_at or (x, y), hide_ref),
               prop('Value', value, value_at or (x, y), False),
               prop('Footprint', footprint, (x, y), True),
               prop('Datasheet', ds, (x, y), True), prop('Description', de, (x, y), True)]
        for k, v in (fields or {}).items():
            out.append(prop(k, v, (x, y), True))
        for p in pins:
            out.append('(pin "%s" (uuid "%s"))' % (p, uid('pin %s %s' % (ref, p))))
        out.append('(instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))' % (NAME, self.root, ref))
        self.items.append('\n'.join(out))

    def part(self, ref, x, y, rot=0, **k):
        key, lib_id, _ = DESIGN[ref]
        self.symbol(lib_id, ref, PARTS[key][0], x, y, rot, fields=part_fields(ref),
                    footprint=PARTS[key][5], **k)

    def write(self, path):
        lib = '\n'.join(self.symbols[k] for k in sorted(self.symbols))
        open(path, 'w').write(
            '(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid "%s") (paper "A4")\n'
            '(title_block (title "Nuflow thermocouple reader") (date "%s") (rev "%s") '
            '(comment 1 "Three type K channels, one per reference zone"))\n'
            '(lib_symbols\n%s\n)\n%s\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n'
            % (self.root, DATE, REV, lib, '\n'.join(self.items)))
        subprocess.check_call([CLI, 'sch', 'upgrade', '--force', path])


# Datasheet and description of each part. The schematic step fills this in and
# the board step copies it, so the two files agree.
LIB_FIELDS = {}


def part_fields(ref):
    _, mfr, mpn, dk, _, _ = PARTS[DESIGN[ref][0]]
    return {'Manufacturer': mfr, 'MPN': mpn, 'DigiKey': dk} if mpn else {}


def build_schematic():
    s = Schematic()
    g = 1.27
    for i, ch in enumerate(CHANNELS):
        n = ch[0]
        x, y = 88 * g, (30 + 36 * i) * g      # Center of the MAX31855.
        up, lo = y - 2 * g, y + 2 * g         # T+ and T- rows.
        s.text('Channel %s: %s zone' % (ch, ZONES[ch]), 14 * g, y - 13 * g, 1.8, True)

        jx = x - 60 * g
        s.part('J%s01' % n, jx, y, ref_at=(jx - 2 * g, y - 5 * g), value_at=(jx + 5 * g, y + 6 * g), just='left')
        s.wire((jx + 6 * g, up), (x - 41 * g, up))
        s.wire((jx + 6 * g, lo), (x - 41 * g, lo))
        s.netname('IN+_' + ch, jx + 7 * g, up)
        s.netname('IN-_' + ch, jx + 7 * g, lo)
        s.wire((jx, y + 6 * g), (jx, y + 7 * g))
        s.power('GND', jx, y + 7 * g)

        fx = x - 38 * g
        s.part('FB%s01' % n, fx, up, 90, ref_at=(fx, up - 4.8 * g), value_at=(fx, up - 3.2 * g))
        s.part('FB%s02' % n, fx, lo, 90, ref_at=(fx, lo + 3.2 * g), value_at=(fx, lo + 4.8 * g))
        cx = x - 23 * g
        s.wire((x - 35 * g, up), (cx, up), (x - 8 * g, up))
        s.wire((x - 35 * g, lo), (cx, lo), (x - 8 * g, lo))
        s.netname('T+_' + ch, x - 33 * g, up)
        s.netname('T-_' + ch, x - 33 * g, lo)
        s.part('C%s01' % n, cx, y, ref_at=(cx + 1.5 * g, y - 0.7 * g), value_at=(cx + 1.5 * g, y + 0.8 * g), just='left')
        s.junction(cx, up)
        s.junction(cx, lo)

        s.part('U%s01' % n, x, y, ref_at=(x + 1.5 * g, y - 8.2 * g), value_at=(x + 2 * g, y + 5.5 * g), just='left')
        s.wire((x, y + 6 * g), (x, y + 7 * g))
        s.power('GND', x, y + 7 * g)
        s.wire((x, y - 8 * g), (x, y - 11 * g))
        s.power('+3V3', x, y - 11 * g)
        # Supply capacitor.
        kx = x - 12 * g
        s.wire((x, y - 11 * g), (kx, y - 11 * g))
        s.junction(x, y - 11 * g)
        s.part('C%s02' % n, kx, y - 8 * g, ref_at=(kx - 7 * g, y - 8.8 * g), value_at=(kx - 7 * g, y - 7.2 * g),
               just='left')
        s.power('GND', kx, y - 5 * g)

        s.wire((x + 8 * g, y - 4 * g), (x + 12 * g, y - 4 * g))
        s.label('SCK', x + 12 * g, y - 4 * g)
        s.wire((x + 8 * g, up), (x + 12 * g, up))
        s.label('DO', x + 12 * g, up, shape='output')
        rx = x + 24 * g
        s.wire((x + 8 * g, lo), (rx, lo), (x + 28 * g, lo))
        s.junction(rx, lo)
        s.label('CS_' + ch, x + 28 * g, lo)
        s.part('R%s01' % n, rx, lo - 3 * g, ref_at=(rx + 1.5 * g, lo - 3.8 * g),
               value_at=(rx + 1.5 * g, lo - 2.2 * g), just='left')
        s.power('+3V3', rx, lo - 6 * g)

    # Cable connector and supply.
    x, y = 196 * g, 30 * g
    s.text('Cable to the control board', 160 * g, y - 13 * g, 1.8, True)
    s.part('J1', x, y, ref_at=(x + 2 * g, y - g), value_at=(x + 2 * g, y + g), just='left')
    px = x - 4 * g
    s.wire((px, y - 6 * g), (x - 27 * g, y - 6 * g))
    s.wire((px, y - 4 * g), (x - 9 * g, y - 4 * g), (x - 9 * g, y + 12 * g))
    for k, (net, shape) in enumerate((('SCK', 'input'), ('DO', 'output'), ('CS_1', 'input'),
                                      ('CS_2', 'input'), ('CS_3', 'input'))):
        yy = y + (k * 2 - 2) * g
        s.wire((px, yy), (x - 13 * g, yy))
        s.label(net, x - 13 * g, yy, 180, shape)
    c = x - 27 * g
    s.power('+3V3', c, y - 6 * g)
    s.wire((c, y - 6 * g), (c, y + 4 * g))
    s.part('C1', c, y + 7 * g, ref_at=(c + 2 * g, y + 6.2 * g), value_at=(c + 2 * g, y + 7.8 * g), just='left')
    s.wire((c, y + 10 * g), (c, y + 12 * g), (x - 9 * g, y + 12 * g))
    s.power('GND', c, y + 12 * g)
    s.junction(c, y - 6 * g)
    s.junction(c, y + 12 * g)
    s.wire((c, y - 6 * g), (c - 10 * g, y - 6 * g))
    s.power('PWR_FLAG', c - 10 * g, y - 6 * g)
    s.wire((c, y + 12 * g), (c - 10 * g, y + 12 * g))
    s.power('PWR_FLAG', c - 10 * g, y + 12 * g)

    s.text('Notes', 160 * g, 56 * g, 1.8, True)
    s.text('1. Supply is 3.3 V only. The MAX31855 absolute maximum is 4.0 V.\n'
           '2. The chips share SCK and DO. Pull one CS low at a time.\n'
           '3. R101, R201 and R301 keep every chip off DO while the controller resets.\n'
           '4. Each chip measures the cold junction with its own die.\n'
           '    Keep each chip beside its socket.\n'
           '5. Do not connect T- to GND or to the chassis. The chip reports a fault.\n'
           '    Keep the thermocouple junctions electrically isolated.\n'
           '6. The bracket pads (MP) connect to GND. The brackets do not\n'
           '    touch the thermocouple contacts.', 160 * g, 59 * g)
    s.text('Mounting holes, M3', 160 * g, 88 * g, 1.8, True)
    for i in range(4):
        hx = (163 + 14 * i) * g
        s.part('H%d' % (i + 1), hx, 94 * g, ref_at=(hx + 2.5 * g, 93.2 * g), value_at=(hx + 2.5 * g, 94.8 * g),
               just='left')
    s.write(PROJ + '/%s.kicad_sch' % NAME)


# -------------------------------------------------------------------- board

def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x + ORIGIN[0]), mm(y + ORIGIN[1]))


ORIGIN = (100.0, 60.0)
F, B = pcbnew.F_Cu, pcbnew.B_Cu


class Layout:
    def __init__(self):
        self.b = pcbnew.NewBoard(PROJ + '/%s.kicad_pcb' % NAME)
        self.nets = {}

    def net(self, name):
        if name not in self.nets:
            item = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(item)
            self.nets[name] = item
        return self.nets[name]

    def place(self, ref, x, y, rot, ref_at, ref_rot=0):
        key, _, pads = DESIGN[ref]
        value, _, _, _, _, fpid = PARTS[key]
        nick, name = fpid.split(':')
        path = (PROJ + '/lib/tc_reader.pretty' if nick == 'tc_reader' else SHARED + 'footprints/%s.pretty' % nick)
        fp = pcbnew.FootprintLoad(path, name)
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        self.b.Add(fp)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        fp.SetPath(pcbnew.KIID_PATH('/' + uid('sym ' + ref)))
        fp.SetSheetname('/')
        fp.SetSheetfile(NAME + '.kicad_sch')
        for k, v in {**LIB_FIELDS[ref], **part_fields(ref)}.items():
            fp.SetField(k, v)
            fp.GetField(k).SetVisible(False)
        if key == 'hole':
            fp.SetExcludedFromBOM(True)
        for pad in fp.Pads():
            num = pad.GetNumber()
            net = pads.get(num)
            if net == 'NC':
                pad.SetNet(self.net('unconnected-(%s-NC-Pad%s)' % (ref, num)))
            elif net:
                # KiCad puts a slash in front of nets named by local labels.
                pad.SetNet(self.net(full(net)))
        t = fp.Reference()
        if key == 'hole':
            # Keep copper out from under a 7 mm washer.
            for pad in fp.Pads():
                pad.SetLocalClearance(mm(2.0))
        if ref_at is None:
            t.SetVisible(False)
        else:
            t.SetPosition(pt(*ref_at))
            t.SetTextAngleDegrees(ref_rot)
            t.SetKeepUpright(False)
            t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
            t.SetTextThickness(mm(0.13))
        return fp

    def track(self, net, width, layer, *pts):
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(width))
            t.SetLayer(layer)
            t.SetNet(self.net(full(net)))
            self.b.Add(t)

    def via(self, net, x, y):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pt(x, y))
        v.SetDrill(mm(0.3))
        v.SetWidth(mm(0.6))
        v.SetNet(self.net(full(net)))
        self.b.Add(v)

    def text(self, s, x, y, size=1.0, layer=pcbnew.F_SilkS, just=0, thick=None):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(pt(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(thick or max(0.13, size * 0.15)))
        t.SetLayer(layer)
        t.SetHorizJustify({-1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 0: pcbnew.GR_TEXT_H_ALIGN_CENTER,
                           1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
        t.SetMirrored(layer == pcbnew.B_SilkS)
        self.b.Add(t)

    def zone(self, layer):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(self.net('GND'))
        m = 0.5
        o = z.Outline()
        o.NewOutline()
        for x, y in ((m, m), (W - m, m), (W - m, H - m), (m, H - m)):
            p = pt(x, y)
            o.Append(p.x, p.y)
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName('GND ' + ('top' if layer == F else 'bottom'))
        self.b.Add(z)


def full(net):
    return '/' + net if net.startswith(('IN', 'T+', 'T-')) else net


# Column positions shared by the three channels.
X_PIN = 17.8          # Socket pin row. The socket front is 0.5 past the edge.
X_FB, X_C, X_U = 21.8, 22.6, 28.0
X_3V3, X_SCK, X_DO = 37.4, 38.2, 39.0
X_J1, Y_J1 = 44.0, 31.0


def build_board():
    lay = Layout()
    b = lay.b
    r = 1.5
    # Outline with rounded corners.
    edge = [((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))]
    for a, c in edge:
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*c))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        b.Add(s)
    k = r * (1 - 2 ** -0.5)
    for a, m, c in (((0, r), (k, k), (r, 0)), ((W - r, 0), (W - k, k), (W, r)),
                    ((W, H - r), (W - k, H - k), (W - r, H)), ((r, H), (k, H - k), (0, H - r))):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(pt(*a), pt(*m), pt(*c))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        b.Add(s)

    for i, (x, y) in enumerate(((3.75, 3.75), (W - 3.75, 3.75), (3.75, H - 3.75), (W - 3.75, H - 3.75))):
        lay.place('H%d' % (i + 1), x, y, 0, None)

    for ch in CHANNELS:
        n, c = ch[0], CY[ch]
        P, M = 'IN+_' + ch, 'IN-_' + ch
        lay.place('J%s01' % n, X_PIN, c, 0, (24.6, c - 8.7))
        # The beads mirror each other about the channel center line.
        lay.place('FB%s02' % n, X_FB, c - 4.2, 270, (24.9, c - 4.2))
        lay.place('FB%s01' % n, X_FB, c + 4.2, 90, (23.8, c + 6.7))
        lay.place('C%s01' % n, X_C, c, 90, (19.4, c))
        lay.place('U%s01' % n, X_U, c, 0, (28.6, c - 3.5))
        lay.place('C%s02' % n, 26.6, c + 4.4, 0, (31.4, c + 4.4))
        lay.place('R%s01' % n, 35.0, c + 0.635, 180, (34.2, c + 3.0))

        # Thermocouple pair: short, equal and mirrored.
        lay.track(M, 0.4, F, (X_PIN, c - 6.85), (X_FB - 1.7, c - 6.85), (X_FB, c - 5.1375))
        lay.track(P, 0.4, F, (X_PIN, c + 6.85), (X_FB - 1.7, c + 6.85), (X_FB, c + 5.1375))
        for net, s in (('T-_' + ch, -1), ('T+_' + ch, 1)):
            lay.track(net, 0.3, F, (X_FB, c + s * 3.2625), (X_FB, c + s * 1.75), (X_C, c + s * 0.95),
                      (24.2, c + s * 0.95), (24.515, c + s * 0.635), (25.525, c + s * 0.635))

        # Supply.
        lay.track('+3V3', 0.4, F, (X_3V3, c + 6.1), (26.2, c + 6.1), (25.65, c + 5.55), (25.65, c + 4.4),
                  (25.525, c + 4.275), (25.525, c + 1.905))
        lay.track('+3V3', 0.3, F, (35.9125, c + 0.635), (X_3V3, c + 0.635))
        lay.track('GND', 0.4, F, (25.525, c - 1.905), (25.525, c - 3.0))
        lay.via('GND', 25.525 + 0.0, c - 3.0)
        lay.track('GND', 0.4, F, (27.55, c + 4.4), (28.9, c + 4.4))
        lay.via('GND', 28.9, c + 4.4)

        # Digital side. B.Cu carries only short hops across the buses.
        lay.track('DO', 0.25, F, (30.475, c - 0.635), (32.4, c - 0.635), (32.965, c - 1.2), (36.5, c - 1.2))
        lay.via('DO', 36.5, c - 1.2)
        lay.track('DO', 0.25, B, (36.5, c - 1.2), (X_DO, c - 1.2))
        lay.via('DO', X_DO, c - 1.2)
        lay.track('SCK', 0.25, F, (30.475, c + 1.905), (36.5, c + 1.905))
        lay.via('SCK', 36.5, c + 1.905)
        lay.track('SCK', 0.25, B, (36.5, c + 1.905), (X_SCK, c + 1.905))
        lay.via('SCK', X_SCK, c + 1.905)
        cs = 'CS_' + ch
        lay.track(cs, 0.25, F, (30.475, c + 0.635), (34.0875, c + 0.635))
        lay.via(cs, 32.7, c + 0.635)
        lay.track(cs, 0.25, B, (32.7, c + 0.635), (40.0, c + 0.635))
        lay.via(cs, 40.0, c + 0.635)

        # Silkscreen for the channel.
        lay.text('%s %s' % (ch, ZONES[ch]), 27.4, c - 7.3, 1.4, just=-1, thick=0.25)
        lay.text('-', 20.3, c - 8.7, 1.5, thick=0.25)
        lay.text('+', 20.3, c + 8.7, 1.5, thick=0.25)
        lay.text(ch, 9.0, c - 1.6, 2.5, pcbnew.B_SilkS, thick=0.4)
        lay.text(ZONES[ch], 9.0, c + 1.8, 1.5, pcbnew.B_SilkS, thick=0.25)
        lay.text('-', 14.8, c - 6.85, 1.5, pcbnew.B_SilkS, thick=0.25)
        lay.text('+', 14.8, c + 6.85, 1.5, pcbnew.B_SilkS, thick=0.25)

    # Buses.
    lay.track('+3V3', 0.5, F, (X_3V3, CY['1'] + 0.635), (X_3V3, CY['3'] + 6.1))
    lay.track('SCK', 0.25, F, (X_SCK, CY['1'] + 1.905), (X_SCK, CY['3'] + 1.905))
    lay.track('DO', 0.25, F, (X_DO, CY['1'] - 1.2), (X_DO, CY['3'] - 1.2))

    # Cable connector. Pin 1 is at the top.
    lay.place('J1', X_J1, Y_J1, 270, (39.3 + 1.7, 28.2))
    lay.place('C1', X_J1, 26.0, 0, (40.7, 26.0))
    pin = {n: Y_J1 + 2 * i for i, n in enumerate(J1_PINS.values())}
    lay.via('+3V3', X_3V3, pin['+3V3'])
    lay.via('+3V3', X_3V3, pin['+3V3'] - 0.8)
    lay.track('+3V3', 0.6, B, (X_3V3, pin['+3V3'] - 0.8), (X_3V3, pin['+3V3']), (X_J1, pin['+3V3']))
    lay.track('+3V3', 0.5, F, (X_J1, pin['+3V3']), (43.05, pin['+3V3'] - 0.95), (43.05, 26.0))
    lay.track('GND', 0.4, F, (44.95, 26.0), (44.95, 24.4))
    lay.via('GND', 44.95, 24.4)
    lay.via('SCK', X_SCK, pin['SCK'])
    lay.track('SCK', 0.25, B, (X_SCK, pin['SCK']), (X_J1, pin['SCK']))
    lay.track('DO', 0.25, F, (X_DO, pin['DO']), (X_J1, pin['DO']))
    y1, y2, y3 = (CY[c] + 0.635 for c in CHANNELS)
    x = 47.4
    lay.track('CS_1', 0.25, F, (40.0, y1), (x - 1, y1), (x, y1 + 1), (x, pin['CS_1'] - 1),
              (x - 1, pin['CS_1']), (X_J1, pin['CS_1']))
    lay.track('CS_2', 0.25, F, (40.0, y2), (40.0, pin['CS_2'] - 1), (41.0, pin['CS_2']), (X_J1, pin['CS_2']))
    lay.track('CS_3', 0.25, F, (40.0, y3), (40.0, pin['CS_3'] + 1), (41.0, pin['CS_3']), (X_J1, pin['CS_3']))

    # Silkscreen.
    for i, n in enumerate(J1_PINS.values()):
        lay.text(n.lstrip('+'), 46.4, Y_J1 + 2 * i, 0.8, just=-1)
        lay.text(n.lstrip('+'), 42.4, Y_J1 + 2 * i, 0.8, pcbnew.B_SilkS, just=-1)
    lay.text('1', 40.6, Y_J1, 1.0, thick=0.2)
    lay.text('3.3 V ONLY', 45.0, 21.8, 1.0, thick=0.2)
    lay.text('NUFLOW TC READER', 25.5, 3.0, 1.5, thick=0.25)
    lay.text('TYPE K  REV %s  2026-12' % REV, 25.5, H - 3.0, 1.0)
    lay.text('NUFLOW TC READER  REV %s' % REV, 25.5, 3.5, 1.2, pcbnew.B_SilkS)
    lay.text('3.3 V ONLY', 34.0, 23.5, 1.2, pcbnew.B_SilkS, thick=0.2)
    lay.text('KEEP TC JUNCTIONS OFF GND', 25.5, H - 3.5, 1.0, pcbnew.B_SilkS)

    # Logos on the back, in the clear strip between channels 2 and 3.
    for i, (name, x) in enumerate((('KiCad_Designed_With', 40.3), ('Open_Source_Hardware', 29.4),
                                   ('Circuit_Stitch', 23.0))):
        fp = pcbnew.FootprintLoad(PROJ + '/../lib/nuflow.pretty', name)
        fp.SetFPID(pcbnew.LIB_ID('nuflow', name))
        fp.SetReference('LOGO%d' % (i + 1))
        b.Add(fp)
        fp.SetPosition(pt(x, 49.7))
        fp.Flip(pt(x, 49.7), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

    lay.zone(F)
    lay.zone(B)
    stitch(lay)
    b.GetTitleBlock().SetTitle('Nuflow thermocouple reader')
    b.GetTitleBlock().SetRevision(REV)
    b.GetTitleBlock().SetDate(DATE)
    path = PROJ + '/%s.kicad_pcb' % NAME
    pcbnew.SaveBoard(path, b)
    write_stackup(path)
    # Fill the zones here. The command line tool reads the limits from the
    # project file, and the Python API does not.
    subprocess.check_call([CLI, 'pcb', 'drc', '--refill-zones', '--save-board', '-o', os.devnull, path])


def stitch(lay):
    """Add GND vias on a grid wherever they clear every other net and hole."""
    from math import hypot
    segs, dots = [], []
    for t in lay.b.GetTracks():
        a, c = t.GetStart(), t.GetEnd()
        w = 0.6 if isinstance(t, pcbnew.PCB_VIA) else pcbnew.ToMM(t.GetWidth())
        segs.append((pcbnew.ToMM(a.x) - ORIGIN[0], pcbnew.ToMM(a.y) - ORIGIN[1],
                     pcbnew.ToMM(c.x) - ORIGIN[0], pcbnew.ToMM(c.y) - ORIGIN[1], w / 2))
    for fp in lay.b.GetFootprints():
        for p in fp.Pads():
            q = p.GetPosition()
            dots.append((pcbnew.ToMM(q.x) - ORIGIN[0], pcbnew.ToMM(q.y) - ORIGIN[1],
                         pcbnew.ToMM(p.GetBoundingRadius()) + (2.0 if not p.GetNumber() else 0)))

    def dist(x, y, s):
        x0, y0, x1, y1, w = s
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy
        t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L)) if L else 0
        return hypot(x - x0 - t * dx, y - y0 - t * dy) - w
    count = 0
    y = 1.5
    while y < H - 1:
        x = 1.5
        while x < W - 1:
            if (all(dist(x, y, s) > 0.3 + 0.35 for s in segs)
                    and all(hypot(x - a, y - c) > d + 0.3 + 0.3 for a, c, d in dots)
                    and min(x, W - x, y, H - y) > 1.0):
                lay.via('GND', x, y)
                count += 1
            x += 5.0 if x < 20 else 4.0
        y += 4.0
    print('stitching vias:', count)


STACKUP = '''
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Purple") (thickness 0.0254))
			(layer "F.Cu" (type "copper") (thickness 0.0356))
			(layer "dielectric 1" (type "core") (thickness 1.524) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.0356))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Purple") (thickness 0.0254))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)'''


def write_stackup(path):
    """Insert the OSH Park two-layer stackup. The Python API cannot set it."""
    t = open(path).read()
    if '(stackup' in t:
        i = t.index('(stackup')
        t = t.replace(block(t, i), '', 1)
    t = t.replace('(setup', '(setup' + STACKUP, 1)
    t = re.sub(r'\(general\s*\(thickness [\d.]+\)', '(general (thickness 1.646)', t, count=1)
    open(path, 'w').write(t)
    subprocess.check_call([CLI, 'pcb', 'upgrade', '--force', path])


def write_project():
    """Write the project file with the OSH Park two-layer limits."""
    rules = {
        'min_clearance': 0.1524, 'min_track_width': 0.1524, 'min_through_hole_diameter': 0.254,
        'min_via_annular_width': 0.127, 'min_via_diameter': 0.508, 'min_copper_edge_clearance': 0.381,
        'min_hole_clearance': 0.2, 'min_hole_to_hole': 0.25, 'min_text_height': 0.8,
        'min_text_thickness': 0.127, 'min_silk_clearance': 0.0, 'min_connection': 0.1524,
        'min_resolved_spokes': 2, 'solder_mask_to_copper_clearance': 0.0, 'max_error': 0.005,
    }
    d = {
        'board': {'design_settings': {'rules': rules, 'track_widths': [0.0, 0.25, 0.3, 0.4, 0.5],
                                      'via_dimensions': [{'diameter': 0.6, 'drill': 0.3}]}},
        'meta': {'filename': NAME + '.kicad_pro', 'version': 3},
        'net_settings': {'classes': [{
            'name': 'Default', 'clearance': 0.2, 'track_width': 0.25, 'via_diameter': 0.6, 'via_drill': 0.3,
            'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_gap': 0.25, 'diff_pair_width': 0.2,
            'diff_pair_via_gap': 0.25, 'wire_width': 6, 'bus_width': 12, 'line_style': 0,
            'priority': 2147483647, 'schematic_color': 'rgba(0, 0, 0, 0.000)',
            'pcb_color': 'rgba(0, 0, 0, 0.000)'}], 'meta': {'version': 4}},
        'sheets': [[uid('root sheet'), 'Root']],
    }
    json.dump(d, open(PROJ + '/%s.kicad_pro' % NAME, 'w'), indent=2)


def write_parts():
    """Write the parts list in the format of the housenumbers project."""
    groups = {}
    for ref, (key, _, _) in DESIGN.items():
        groups.setdefault(key, []).append(ref)
    with open(PROJ + '/parts/tc_reader_parts.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Quantity', 'Manufacturer Part Number', 'Manufacturer', 'Digi-Key Part Number',
                    'Description', 'Customer Reference'])
        for key, (_, mfr, mpn, dk, desc, _) in PARTS.items():
            if mpn:
                # One pack of five sockets covers the three positions.
                w.writerow([1 if key == 'socket' else len(groups[key]), mpn, mfr, dk, desc, ' '.join(groups[key])])
        w.writerow([1, 'PHR-7', 'JST Sales America Inc.', '455-1161-ND', 'JST PH housing, 7 pins, for the J1 cable', 'J1 cable'])
        w.writerow([7, 'SPH-002T-P0.5S', 'JST Sales America Inc.', '455-1127-1-ND',
                    'JST PH crimp contact, 24-30 AWG, for the J1 cable', 'J1 cable'])


if __name__ == '__main__':
    write_libs()
    write_project()
    build_schematic()
    build_board()
    write_parts()
