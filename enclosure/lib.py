"""Shared FreeCAD helpers for the Nuflow enclosure.

Import this from a script run by freecadcmd. Units are mm.

Contents:
    box, cyl, cone, rrect, slot, prism, text, tube_path  solids in world axes
    letters, spaced_text                           text with even letter spacing
    svg_path                                       printed ink as an SVG path
    artwork                                        a printed logo
    cut_all, fuse_all, moved                       booleans and placement
    Sheet                                          folded sheet metal with its flat pattern
    flat_plate                                     a sheet part with no bends
    write_dxf, read_dxf                            flat pattern files
    part, check_parts, export_parts, run           the builder interface
    collect                                        every part of every module

Test:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd test_lib.py
"""
import json
import math
import os
import sys

import FreeCAD as App
import Part

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P  # noqa: E402

V = App.Vector
AXES = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}
KINDS = ("sheet_metal", "bought", "oven", "print")


# ------------------------------------------------------------------ solids

def box(x0, x1, y0, y1, z0, z1):
    """A box between two corners. The order within each pair does not matter."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _swept(axis, p, q, a):
    """Map (p, q) in the plane across axis, and a along it, to world axes.

    axis x: p=y, q=z.  axis y: p=x, q=z.  axis z: p=x, q=y.
    """
    return {"x": V(a, p, q), "y": V(p, a, q), "z": V(p, q, a)}[axis]


def cyl(axis, center, d, span):
    """A cylinder of diameter d along axis. center is the other two coordinates in x, y, z order."""
    a0, a1 = sorted(span)
    return Part.makeCylinder(d / 2, a1 - a0, _swept(axis, *center, a0), AXES[axis])


def cone(axis, center, d0, d1, span):
    """A cone from diameter d0 at span[0] to d1 at span[1]."""
    a0, a1 = span
    return Part.makeCone(d0 / 2, d1 / 2, abs(a1 - a0), _swept(axis, *center, a0),
                         AXES[axis] * (1 if a1 > a0 else -1))


def _rrect_wire(point, w, h, r):
    """A rounded rectangle wire centered on (0, 0). point maps (p, q) to 3D."""
    r = min(r, w / 2, h / 2)
    if r <= 1e-6:
        c = [point(-w / 2, -h / 2), point(w / 2, -h / 2), point(w / 2, h / 2), point(-w / 2, h / 2)]
        return Part.makePolygon(c + c[:1])
    edges, k = [], math.sqrt(0.5) * r
    corners = [(w / 2 - r, -h / 2 + r, 1, -1), (w / 2 - r, h / 2 - r, 1, 1),
               (-w / 2 + r, h / 2 - r, -1, 1), (-w / 2 + r, -h / 2 + r, -1, -1)]
    arcs = []
    for cx, cy, sx, sy in corners:
        a, b = (cx + sx * r, cy), (cx, cy + sy * r)
        if sx * sy < 0:
            a, b = b, a
        arcs.append((a, (cx + sx * k, cy + sy * k), b))
    for i, (a, m, b) in enumerate(arcs):
        edges.append(Part.Arc(point(*a), point(*m), point(*b)).toShape())
        n = arcs[(i + 1) % 4][0]
        if math.dist(b, n) > 1e-7:
            edges.append(Part.makeLine(point(*b), point(*n)))
    return Part.Wire(edges)


def rrect(axis, center, w, h, r, span):
    """A rounded prism along axis. w is along the first other axis, h along the second."""
    a0, a1 = sorted(span)
    wire = _rrect_wire(lambda p, q: _swept(axis, center[0] + p, center[1] + q, a0), w, h, r)
    return Part.Face(wire).extrude(AXES[axis] * (a1 - a0))


def slot(axis, center, w, h, span):
    """An obround prism. The longer of w and h sets its direction."""
    return rrect(axis, center, w, h, min(w, h) / 2, span)


def prism(axis, points, span):
    """A polygon of (p, q) points, extruded along axis."""
    a0, a1 = sorted(span)
    pts = [_swept(axis, p, q, a0) for p, q in points]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(AXES[axis] * (a1 - a0))


def tube_path(points, d, bend_r=None):
    """A round bar along straight segments, with rounded corners. For wire, conduit and capillary."""
    pts = [V(*p) for p in points]
    r = bend_r or 2 * d
    edges, last = [], pts[0]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = (a - b).normalize(), (c - b).normalize()
        ang = u.getAngle(w)
        if abs(ang - math.pi) < 1e-6:
            continue
        cut = min(r / math.tan(ang / 2), (b - a).Length * 0.49, (c - b).Length * 0.49)
        rr = cut * math.tan(ang / 2)
        mid = (u + w).normalize()
        center = b + mid * (rr / math.sin(ang / 2))
        p, q = b + u * cut, b + w * cut
        if (p - last).Length > 1e-6:
            edges.append(Part.makeLine(last, p))
        edges.append(Part.Arc(p, center - mid * rr, q).toShape())
        last = q
    edges.append(Part.makeLine(last, pts[-1]))
    path = Part.Wire(edges)
    profile = Part.Wire(Part.makeCircle(d / 2, pts[0], (pts[1] - pts[0]).normalize()))
    return path.makePipeShell([profile], True, True)


def fuse_all(shapes):
    shapes = list(shapes)
    out = shapes[0]
    if len(shapes) > 1:
        out = out.multiFuse(shapes[1:])
    return out.removeSplitter()


def cut_all(shape, cutters):
    cutters = list(cutters)
    return shape.cut(Part.makeCompound(cutters)) if cutters else shape


def moved(shape, x=0, y=0, z=0):
    out = shape.copy()
    out.translate(V(x, y, z))
    return out


def _glyphs(string, path, size):
    """One flat shape per printed character. Overlapping strokes in the font are merged."""
    def turn(wire):
        pts = wire.discretize(Number=60)
        return sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))

    out = []
    for char in Part.makeWireString(string, path, size, 0.0):
        if not char:
            continue
        turns = [turn(w) for w in char]
        solid_sign = math.copysign(1, max(turns, key=abs))      # holes wind the other way
        faces = [(_face_up(Part.Face(w)), a * solid_sign > 0) for w, a in zip(char, turns)]
        shape = fuse_all(f for f, is_ink in faces if is_ink)
        out.append(cut_all(shape, [f for f, is_ink in faces if not is_ink]))
    return out


def text(string, font, cap, x, z, y_face, align="LEFT", width=None, depth=P.INK_T):
    """Printed text on a face at y_face, read from the front. Returns a compound of solids.

    cap is the height of a flat capital, measured on the letter H. width
    stretches the text to an exact width. x is the left edge or the center of
    the ink, and z is the baseline. The ink stands proud of the face, toward -Y.
    """
    path = font if os.path.isabs(font) else os.path.join(P.HERE, font)
    scale = cap / _glyphs("H", path, 10.0)[0].BoundBox.YLength
    flat = Part.makeCompound(_glyphs(string, path, 10.0 * scale))
    if width:
        m = App.Matrix()
        m.A11 = width / flat.optimalBoundingBox().XLength
        flat = flat.transformGeometry(m)
    bb = flat.optimalBoundingBox()
    ink = Part.makeCompound([_solid(s) for s in flat.extrude(V(0, 0, depth)).Solids])
    dx = x - (bb.XMin if align == "LEFT" else bb.Center.x)
    ink.Placement = App.Placement(V(dx, y_face, z), App.Rotation(V(1, 0, 0), 90))
    return ink


def letters(string, cap, y_face):
    """Return (shape, ink width) for each letter, centered at x=0 on the baseline. A space is None."""
    out = []
    for char in string:
        if char == " ":
            out.append((None, 0.6 * cap))
            continue
        shape = text(char, P.FONT, cap, 0, 0, y_face, align="CENTER")
        out.append((shape, shape.optimalBoundingBox().XLength))
    return out


def spaced_text(entry, y_face=0):
    """Text at its natural letter shapes, from an entry like those in P.PRINT_TEXT.

    entry holds width, the exact width of the ink, or gap, the space between letters.
    """
    glyphs = letters(entry["text"], entry["cap"], y_face)
    ink, spaces = sum(w for _, w in glyphs), len(glyphs) - 1
    gap = entry["gap"] if "gap" in entry else (entry["width"] - ink) / spaces
    if gap < 0.2:
        raise ValueError(f"{entry['name']}: the letters are too close")
    x = entry["x"] - ((ink + gap * spaces) / 2 if entry["align"] == "CENTER" else 0)
    out = []
    for shape, w in glyphs:
        if shape:
            out.append(moved(shape, x=x + w / 2, z=entry["z"]))
        x += w + gap
    return Part.makeCompound([s for c in out for s in c.Solids])


def svg_path(shape, x0, z1):
    """The front faces of printed ink as one SVG path, in mm from the top left corner at (x0, z1)."""
    out = []
    for face in shape.Faces:
        if face.normalAt(0, 0).y > -0.99:
            continue
        for wire in face.Wires:
            pts = []
            for edge in wire.OrderedEdges:
                straight = isinstance(edge.Curve, Part.Line)
                p = [v.Point for v in edge.Vertexes] if straight else edge.discretize(Deflection=0.004)
                if edge.Orientation == "Reversed" and not straight:
                    p = p if pts and (p[0] - pts[-1]).Length < (p[-1] - pts[-1]).Length else p[::-1]
                if pts and (p[-1] - pts[-1]).Length < (p[0] - pts[-1]).Length:
                    p = p[::-1]
                elif not pts and len(wire.Edges) > 1:
                    after = [v.Point for v in wire.OrderedEdges[1].Vertexes]
                    if min((p[0] - q).Length for q in after) < min((p[-1] - q).Length for q in after):
                        p = p[::-1]
                pts += p if not pts else p[1:]
            xy = [(q.x - x0, z1 - q.z) for q in pts]
            out.append("M" + "L".join(f"{a:.3f},{b:.3f}" for a, b in xy[:-1]) + "Z")
    return "".join(out)


def artwork(path, height, x, z, y_face, depth=P.INK_T):
    """Printed artwork from a polygon JSON file, centered at (x, z) and height tall.

    The file holds a list of polygons. Each polygon is a list of rings: the
    outline first, then its holes. Its y axis points up.
    """
    polys = json.load(open(path if os.path.isabs(path) else os.path.join(P.HERE, path)))
    xs = [p[0] for poly in polys for ring in poly for p in ring]
    ys = [p[1] for poly in polys for ring in poly for p in ring]
    scale = height / (max(ys) - min(ys))
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    solids = []
    for poly in polys:
        rings = []
        for ring in poly:
            pts = [(x + (a - cx) * scale, z + (b - cy) * scale) for a, b in ring]
            pts = [p for p, q in zip(pts, pts[1:] + pts[:1]) if math.dist(p, q) > 1e-6]
            rings.append(prism("y", pts, (y_face - depth, y_face)))
        solids.append(cut_all(rings[0], rings[1:]))
    return Part.makeCompound(solids)


# ------------------------------------------------------------------ sheet metal

class Sheet:
    """A folded sheet metal part made of rectangles joined by 90 degree bends.

    The root is a plate. Each flange is a plate bent up from an edge of its
    parent. All sizes are outside sizes, as measured on the finished part.

    A plate has local axes. u and v lie in the plate and the sheet fills
    0 to t along the plate normal n = u x v.
        root:    u and v are the coordinates given to Sheet().
        flange:  u is the parent's coordinate along the shared edge. v is the
                 distance from the parent's outside face, measured along the flange.

    A flange bends toward +n when up=True and toward -n when up=False.

    Example, a U channel:
        s = Sheet("crs_16ga", -50, 50, 0, 200)
        s.hole(0, 100, 5)
        right = s.flange("E", 25)
        right.hole(20, 15, 4.5)
        s.flange("W", 25)
        shape, flat = s.build(origin=(0, 0, 0), u=(1, 0, 0), v=(0, 1, 0))
    """

    def __init__(self, material, u0, u1, v0, v1, name=""):
        m = P.MATERIALS[material]
        self.material, self.name = material, name
        self.t, self.r, self.k = m["t"], m["r_in"], m["k"]
        self.setback = self.t + self.r
        self.allowance = math.pi / 2 * (self.r + self.k * self.t)
        self.relief = 0.5               # cut past the bend tangent line
        self.relief_w = max(1.0, self.t)
        self.root = _Plate(self, None, None, u0, u1, v0, v1)
        self.warnings = []

    # The root's methods, for short scripts.
    def flange(self, *a, **k):
        return self.root.flange(*a, **k)

    def hole(self, *a, **k):
        return self.root.hole(*a, **k)

    def rect(self, *a, **k):
        return self.root.rect(*a, **k)

    def slot(self, *a, **k):
        return self.root.slot(*a, **k)

    def poly(self, *a, **k):
        return self.root.poly(*a, **k)

    def build(self, origin=(0, 0, 0), u=(1, 0, 0), v=(0, 1, 0)):
        """Return (folded solid, flat). origin, u and v place the root's axes in the world."""
        self.warnings = []
        solids, faces, bends = [], [], []
        self.root._emit(App.Matrix(), App.Matrix(), solids, faces, bends)
        shape = fuse_all(solids)
        if shape.ShapeType != "Solid":
            if len(shape.Solids) != 1:
                raise ValueError(f"{self.name}: the folded part is {len(shape.Solids)} solids")
            shape = shape.Solids[0]
        outline = fuse_all(faces)
        if len(outline.Faces) != 1:
            raise ValueError(f"{self.name}: the flat pattern has {len(outline.Faces)} faces")
        face = outline.Faces[0]
        bb = face.BoundBox
        shift = V(-bb.XMin, -bb.YMin, 0)
        face = face.copy()
        face.translate(shift)
        for b in bends:
            b["p0"] = (b["p0"][0] + shift.x, b["p0"][1] + shift.y)
            b["p1"] = (b["p1"][0] + shift.x, b["p1"][1] + shift.y)
        shape = shape.copy()
        shape.transformShape(_frame(V(*origin), V(*u), V(*v)), True)
        flat = dict(face=face, bends=bends, t=self.t, r_in=self.r, k=self.k, material=self.material,
                    size=(bb.XLength, bb.YLength), warnings=list(self.warnings))
        return shape, flat


def _frame(origin, u, v):
    u, v = u.normalize(), v.normalize()
    n = u.cross(v)
    if abs(n.Length - 1) > 1e-6:
        raise ValueError("u and v must be at right angles")
    return App.Matrix(u.x, v.x, n.x, origin.x, u.y, v.y, n.y, origin.y, u.z, v.z, n.z, origin.z, 0, 0, 0, 1)


def _face(points):
    pts = [V(*p) for p in points]
    return Part.Face(Part.makePolygon(pts + pts[:1]))


def _face_up(face):
    """Return the face with its normal toward +Z, so faces merge cleanly."""
    return face if face.normalAt(0, 0).z > 0 else face.reversed()


def _solid(shape):
    """Return the solid with its faces pointing outward."""
    return shape if shape.Volume > 0 else shape.reversed()


def _placed(shape, m):
    out = shape.copy()
    out.transformShape(m, True)
    return out


def _axes(origin, x, y, z):
    """The matrix that takes local x, y and z to these vectors."""
    return App.Matrix(x.x, y.x, z.x, origin.x, x.y, y.y, z.y, origin.y, x.z, y.z, z.z, origin.z, 0, 0, 0, 1)


class _Plate:
    """One flat rectangle of a Sheet.

    The caller's u may run against this plate's internal x axis. side is +1 or
    -1 and gives x = side * u. This keeps every internal frame right-handed,
    so the flat pattern is never a mirror image.
    """

    def __init__(self, sheet, parent, edge, u0, u1, v0, v1, up=True, span=None):
        self.sheet, self.parent, self.edge = sheet, parent, edge
        self.u0, self.u1, self.v0, self.v1 = u0, u1, v0, v1
        self.up, self.span, self.side = up, span, 1
        self.cuts, self.children = [], []

    # ---- what the caller adds
    def flange(self, edge, length, span=None, up=True):
        """Bend a flange from edge N (+v), S (-v), E (+u) or W (-u). Returns the new plate.

        length is the outside length. span limits the flange to part of the
        edge, in this plate's coordinates. Without a span, the flange takes
        the whole edge and leaves room for the flanges on the next edges.
        A flange plate has no S edge, because its own bend is there.
        One edge can hold more than one flange when each has a span.
        """
        if edge not in "NSEW" or len(edge) != 1:
            raise ValueError(f"unknown edge {edge}")
        if self.parent and edge == "S":
            raise ValueError("a flange has no free S edge")
        if any(c.edge == edge and not (span and c.span) for c in self.children):
            raise ValueError(f"edge {edge} already has a flange")
        child = _Plate(self.sheet, self, edge, None, None, 0.0, length, up, span)
        self.children.append(child)
        return child

    def hole(self, u, v, d):
        """A round hole of diameter d."""
        self.cuts.append(("circle", u, v, d))
        return self

    def rect(self, u, v, w, h, r=0.0):
        """A rounded rectangle, w along u and h along v."""
        self.cuts.append(("rect", u, v, w, h, r))
        return self

    def slot(self, u, v, w, h):
        """An obround."""
        return self.rect(u, v, w, h, min(w, h) / 2)

    def poly(self, points):
        """A polygon cutout. It may cross a free edge, but not a bend."""
        self.cuts.append(("poly", list(points)))
        return self

    # ---- geometry
    def _pt(self, u, v, n=0.0):
        """Local 3D point for the caller's (u, v)."""
        return V(self.side * u, v, n)

    def _tangents(self):
        """Bend tangent line of each bent edge, in the caller's coordinates."""
        s = self.sheet.setback
        at = {"N": lambda: self.v1 - s, "S": lambda: self.v0 + s,
              "E": lambda: self.u1 - s, "W": lambda: self.u0 + s}
        lim = {c.edge: at[c.edge]() for c in self.children}
        if self.parent:
            lim["S"] = s
        return lim

    def _child_span(self, c, lim):
        if c.span:
            return min(c.span), max(c.span)
        along_u, rel = c.edge in "NS", self.sheet.relief
        lo, hi = (self.u0, self.u1) if along_u else (self.v0, self.v1)
        a, b = ("W", "E") if along_u else ("S", "N")
        return (lim[a] + rel if a in lim else lo), (lim[b] - rel if b in lim else hi)

    def _rect(self, along_u, a0, a1, b0, b1):
        """A face from a0 to a1 along an edge and b0 to b1 across it."""
        c = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        return _face([self._pt(*(p if along_u else p[::-1])) for p in c])

    def _outline(self, lim):
        """The plate up to its tangent lines, with bend reliefs and open corners."""
        sheet = self.sheet
        bottom = lim["S"] if self.parent else self.v0
        face = self._rect(True, self.u0, self.u1, bottom, self.v1)
        edges = {c.edge for c in self.children}
        for c in self.children:
            along_u = c.edge in "NS"
            a, b = self._child_span(c, lim)
            lo, hi = (self.u0, self.u1) if along_u else (bottom, self.v1)
            out = 1 if c.edge in "NE" else -1
            line = lim[c.edge]
            far = {"N": self.v1, "S": self.v0, "E": self.u1, "W": self.u0}[c.edge] + out
            deep = line - out * sheet.relief
            face = face.cut(self._rect(along_u, a, b, line, far))
            for end, free, next_edge, step in ((a, lo, "W" if along_u else "S", -1),
                                               (b, hi, "E" if along_u else "N", 1)):
                if next_edge in edges:
                    stop = free + step                  # two bends meet: open the corner
                elif abs(end - free) < 1e-6:
                    continue                            # the flange reaches the free end
                else:
                    stop = end + step * sheet.relief_w  # a relief slot beside the flange
                face = face.cut(self._rect(along_u, end, stop, deep, far))
        return face

    def _cutters(self, lim):
        out = []
        for cut in self.cuts:
            if cut[0] == "circle":
                _, u, v, d = cut
                out.append(Part.Face(Part.Wire(Part.makeCircle(d / 2, self._pt(u, v)))))
                ext = (u - d / 2, u + d / 2, v - d / 2, v + d / 2)
            elif cut[0] == "rect":
                _, u, v, w, h, r = cut
                out.append(Part.Face(_rrect_wire(lambda p, q: self._pt(u + p, v + q), w, h, r)))
                ext = (u - w / 2, u + w / 2, v - h / 2, v + h / 2)
            else:
                us, vs = zip(*cut[1])
                out.append(_face([self._pt(*p) for p in cut[1]]))
                ext = (min(us), max(us), min(vs), max(vs))
            self._check_cut(cut, ext, lim)
        return out

    def _check_cut(self, cut, ext, lim):
        """Stop on a cut that enters a bend. Warn when it is close to one."""
        sheet = self.sheet
        for edge, line in lim.items():
            lo, hi = ext[:2] if edge in "NS" else ext[2:]
            spans = [self._child_span(c, lim) for c in self.children if c.edge == edge] or [(self.u0, self.u1)]
            if all(hi < a or lo > b for a, b in spans):
                continue
            gap = {"N": line - ext[3], "S": ext[2] - line, "E": line - ext[1], "W": ext[0] - line}[edge]
            if gap < -1e-6:
                raise ValueError(f"{sheet.name}: {cut} crosses the bend on edge {edge}")
            if gap + sheet.setback < P.CUTOUT_TO_BEND - 1e-6:
                sheet.warnings.append(f"{cut} is {gap + sheet.setback:.1f} mm from the outside of the {edge} bend")

    def _emit(self, m3, m2, solids, faces, bends):
        """Add this plate and its flanges. m3 places the folded part and m2 the flat pattern."""
        sheet = self.sheet
        t, r, s, w = sheet.t, sheet.r, sheet.setback, sheet.allowance
        lim = self._tangents()
        face = self._outline(lim)
        cutters = self._cutters(lim)
        if cutters:
            face = face.cut(Part.makeCompound(cutters))
        if len(face.Faces) != 1:
            raise ValueError(f"{sheet.name}: a plate has {len(face.Faces)} pieces after its cuts")
        face = face.Faces[0]
        solids.append(_placed(_solid(face.extrude(V(0, 0, t))), m3))
        faces.append(_placed(_face_up(face), m2))
        n = V(0, 0, 1)
        for c in self.children:
            a, b = self._child_span(c, lim)
            if a >= b:
                raise ValueError(f"{sheet.name}: flange {c.edge} has no length")
            c.u0, c.u1 = a, b
            if c.v1 < P.MIN_FLANGE - 1e-6:
                sheet.warnings.append(f"flange {c.edge} is {c.v1:.1f} mm long, under {P.MIN_FLANGE:.1f}")
            along_u = c.edge in "NS"
            y_dir = {"N": V(0, 1, 0), "S": V(0, -1, 0), "E": V(self.side, 0, 0), "W": V(-self.side, 0, 0)}[c.edge]
            x_dir = y_dir.cross(n)
            along = V(self.side, 0, 0) if along_u else V(0, 1, 0)      # +u of the flange
            c.side = 1 if x_dir.dot(along) > 0 else -1
            nominal = {"N": self.v1, "S": self.v0, "E": self.u1, "W": self.u0}[c.edge]
            base = self._pt(0, nominal) if along_u else self._pt(nominal, 0)
            tangent = base - y_dir * s
            corners = [(a, 0), (b, 0), (b, 1), (a, 1)]
            # The bend: turn the sheet's cross section about the bend axis.
            section = _face([tangent + along * p + n * (q * t) for p, q in corners])
            axis_z, turn = (t + r, 1) if c.up else (-r, -1)
            solids.append(_placed(_solid(section.revolve(tangent + n * axis_z, x_dir * turn, 90)), m3))
            if c.up:
                fold = _axes(base, x_dir, n, y_dir * -1)
            else:
                fold = _axes(base - y_dir * t + n * t, x_dir, n * -1, y_dir)
            # The flat pattern: a strip as long as the bend allowance, then the flange.
            strip = _face([tangent + along * p + y_dir * (q * w) for p, q in corners])
            faces.append(_placed(_face_up(strip), m2))
            flat = _axes(tangent + y_dir * (w - s), x_dir, y_dir, n)
            p0, p1 = (m2.multVec(tangent + along * p + y_dir * (w / 2)) for p in (a, b))
            bends.append(dict(p0=(p0.x, p0.y), p1=(p1.x, p1.y), angle=90.0, up=c.up, r_in=r, edge=c.edge))
            c._emit(m3.multiply(fold), m2.multiply(flat), solids, faces, bends)


def flat_plate(material, u0, u1, v0, v1, name=""):
    """A sheet part with no bends. It has the same methods as Sheet."""
    return Sheet(material, u0, u1, v0, v1, name)


# ------------------------------------------------------------------ DXF

def write_dxf(flat, path):
    """Write a flat pattern as an R12 DXF in mm.

    Layer CUT holds the outline and holes as LINE, ARC and CIRCLE entities.
    BEND_UP and BEND_DOWN hold the bend centerlines. The pattern shows the
    face the up bends rise from. An up bend folds toward the viewer.
    COUNTERSINK holds the outside circle of each 90 degree countersink, on
    the face that the pattern shows. The through hole is on CUT.
    """
    rows = []

    def put(*pairs):
        for code, value in pairs:
            rows.append(str(code))
            rows.append(f"{value:.6f}" if isinstance(value, float) else str(value))

    bb = flat["face"].BoundBox
    put((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"), (9, "$INSUNITS"), (70, 4),
        (9, "$EXTMIN"), (10, 0.0), (20, 0.0), (9, "$EXTMAX"), (10, bb.XLength), (20, bb.YLength), (0, "ENDSEC"))
    put((0, "SECTION"), (2, "TABLES"), (0, "TABLE"), (2, "LTYPE"), (70, 2),
        (0, "LTYPE"), (2, "CONTINUOUS"), (70, 0), (3, "Solid"), (72, 65), (73, 0), (40, 0.0),
        (0, "LTYPE"), (2, "DASHED"), (70, 0), (3, "Dashed"), (72, 65), (73, 2), (40, 6.0), (49, 4.0), (49, -2.0),
        (0, "ENDTAB"), (0, "TABLE"), (2, "LAYER"), (70, 4))
    for name, color, line in (("CUT", 7, "CONTINUOUS"), ("BEND_UP", 5, "DASHED"), ("BEND_DOWN", 1, "DASHED"), ("COUNTERSINK", 3, "CONTINUOUS")):
        put((0, "LAYER"), (2, name), (70, 0), (62, color), (6, line))
    put((0, "ENDTAB"), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES"))

    def line(layer, a, b):
        put((0, "LINE"), (8, layer), (10, float(a[0])), (20, float(a[1])), (30, 0.0),
            (11, float(b[0])), (21, float(b[1])), (31, 0.0))

    for edge in flat["face"].Edges:
        curve, ends = edge.Curve, [v.Point for v in edge.Vertexes]
        if isinstance(curve, Part.Circle):
            c = curve.Center
            if edge.isClosed():
                put((0, "CIRCLE"), (8, "CUT"), (10, c.x), (20, c.y), (30, 0.0), (40, curve.Radius))
                continue
            # DXF arcs run counterclockwise. The midpoint shows which way this edge runs.
            mid = edge.valueAt((edge.FirstParameter + edge.LastParameter) / 2)
            a0, a1, am = (math.degrees(math.atan2(p.y - c.y, p.x - c.x)) % 360 for p in (ends[0], ends[-1], mid))
            if (am - a0) % 360 > (a1 - a0) % 360:
                a0, a1 = a1, a0
            put((0, "ARC"), (8, "CUT"), (10, c.x), (20, c.y), (30, 0.0), (40, curve.Radius), (50, a0), (51, a1))
        elif isinstance(curve, Part.Line):
            line("CUT", ends[0], ends[-1])
        else:
            pts = edge.discretize(Deflection=0.02)
            for a, b in zip(pts, pts[1:]):
                line("CUT", a, b)
    for x, y, d in flat.get("countersinks", ()):
        put((0, "CIRCLE"), (8, "COUNTERSINK"), (10, float(x)), (20, float(y)), (30, 0.0), (40, d / 2))
    for b in flat["bends"]:
        line("BEND_UP" if b["up"] else "BEND_DOWN", b["p0"], b["p1"])
    put((0, "ENDSEC"), (0, "EOF"))
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


def read_dxf(path):
    """Return the entities of a DXF from write_dxf, as dicts. For tests."""
    raw = open(path).read().split("\n")
    pairs = [(int(raw[i]), raw[i + 1]) for i in range(0, len(raw) - 1, 2)]
    out, active = [], False
    for code, value in pairs:
        if code == 2 and value == "ENTITIES":
            active = True
        elif active and code == 0:
            if value == "ENDSEC":
                break
            out.append({"type": value})
        elif active and out:
            out[-1]["layer" if code == 8 else code] = value if code == 8 else float(value)
    return out


# ------------------------------------------------------------------ builder interface

def part(name, group, shape, material, kind, flat=None, **extra):
    """One entry of a builder's list.

    extra keys the renderer may use:
        asset   model file in this folder that replaces the shape in the render
        matrix  4 x 4 list that places the asset, in mm
        note    a short remark for the parts list
    """
    if kind not in KINDS:
        raise ValueError(f"{name}: unknown kind {kind}")
    if material not in P.MATERIALS:
        raise ValueError(f"{name}: unknown material {material}")
    if kind == "sheet_metal" and flat is None:
        raise ValueError(f"{name}: a sheet metal part needs its flat pattern")
    return dict(name=name, group=group, shape=shape, material=material, kind=kind, flat=flat, **extra)


def sheet_part(name, group, sheet, origin, u, v, **extra):
    """Build a Sheet, place it, and return its entry."""
    sheet.name = sheet.name or name
    shape, flat = sheet.build(origin, u, v)
    return part(name, group, shape, sheet.material, "sheet_metal", flat, **extra)


def door_pose():
    """The hinge data that every part of the door carries. The renderer uses it to open the door."""
    return dict(point=[0.0, P.HINGE_Y, P.HINGE_Z], axis=[1.0, 0.0, 0.0], open_deg=P.DOOR_OPEN_DEG)


def mass(entry):
    """Mass in kg."""
    return entry["shape"].Volume * P.MATERIALS[entry["material"]]["density"]


def overlaps(parts, min_volume=0.5, ignore=()):
    """Return (name, name, mm3) for each pair of parts that share volume.

    ignore holds pairs of names that may overlap, such as a screw in its nut.
    """
    skip, out = {frozenset(p) for p in ignore}, []
    solid = [p for p in parts if p["kind"] != "print"]
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            if frozenset((a["name"], b["name"])) in skip:
                continue
            if a["shape"].BoundBox.intersect(b["shape"].BoundBox):
                volume = a["shape"].common(b["shape"]).Volume
                if volume > min_volume:
                    out.append((a["name"], b["name"], round(volume, 1)))
    return out


def check_parts(parts):
    """Return a list of problems with names, shapes and flat patterns."""
    bad, seen = [], set()
    for p in parts:
        name = p["name"]
        if name in seen:
            bad.append(f"{name}: name used twice")
        seen.add(name)
        if not p["shape"].isValid() or p["shape"].Volume <= 0:
            bad.append(f"{name}: invalid shape")
        if p["kind"] == "sheet_metal":
            if len(p["shape"].Solids) != 1:
                bad.append(f"{name}: {len(p['shape'].Solids)} solids")
            bad += [f"{name}: {w}" for w in p["flat"]["warnings"]]
    return bad


def export_parts(parts, module, out=None):
    """Write STEP, STL and DXF files and a manifest for one builder.

    Files go to out, or to build/<module>. manifest.json lists every part for the
    renderer. STL files are in mm and world axes, so parts load in place.
    """
    out = out or os.path.join(P.OUT, "build", module)
    for sub in ("step", "stl", "dxf"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    rows = []
    for p in parts:
        name = p["name"]
        p["shape"].exportStep(os.path.join(out, "step", f"{name}.step"))
        import MeshPart
        mesh = MeshPart.meshFromShape(Shape=p["shape"], LinearDeflection=0.05, AngularDeflection=0.15)
        mesh.write(os.path.join(out, "stl", f"{name}.stl"))
        row = {k: v for k, v in p.items() if k not in ("shape", "flat")}
        row.update(look=P.MATERIALS[p["material"]]["look"], stl=f"stl/{name}.stl", step=f"step/{name}.step",
                   mass_kg=round(mass(p), 4))
        if p["flat"]:
            write_dxf(p["flat"], os.path.join(out, "dxf", f"{name}.dxf"))
            row.update(dxf=f"dxf/{name}.dxf", flat_size=[round(x, 2) for x in p["flat"]["size"]],
                       bends=len(p["flat"]["bends"]))
        rows.append(row)
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(rows, f, indent=1)
    return rows


MODULES = ("oven", "bay", "front_panel", "internals", "warning_plate")


def collect():
    """Build every module and return one list of parts. Each part gets a module key."""
    import importlib
    parts = []
    for name in MODULES:
        for p in importlib.import_module(name).build():
            p["module"] = name
            parts.append(p)
    names = [p["name"] for p in parts]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        raise ValueError(f"part names used twice: {twice}")
    return parts


def run(module, build, ignore=()):
    """Build, check and export one module. build_all.py calls this."""
    parts = build()
    problems = check_parts(parts) + [f"overlap {o}" for o in overlaps(parts, ignore=ignore)]
    export_parts(parts, module)
    print(f"{module}: {len(parts)} parts, {len(problems)} problems")
    for line in problems:
        print("  " + line)
    return parts, problems
