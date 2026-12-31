"""Write full-size paper templates of the front panel holes and the display module.

    python3 template.py

Output, in artwork/ here or in NUFLOW_OUT:
    panel_template.pdf   three US Letter landscape pages at true size
    panel_template.svg   the whole panel on one sheet, 1 unit = 1 mm

Page 1 is the display module over its panel holes. Lay the real module on it.
Pages 2 and 3 are the left and right halves of the panel. They overlap. Join them
at the dashed line.

Print at 100%, with "fit to page" off. Check the scale bars with calipers first.
Every page is seen from the front of the panel.
"""
import os

import params as P

PAGE = (279.4, 215.9)                       # US Letter landscape, mm
MARGIN = 8.0
PT = 72 / 25.4
K = 0.5522847498                            # Bezier circle constant
BLACK, BLUE, RED = (0, 0, 0), (0, 0.35, 0.8), (0.8, 0, 0)
CROSS = 4.0                                 # center marks reach this far past a hole
JOIN_OVERLAP = 40.0


class Pdf:
    """A small PDF writer for lines, circles and text. Coordinates are mm from the page's lower left corner."""

    def __init__(self):
        self.pages = []

    def page(self):
        self.pages.append([])

    def _add(self, s):
        self.pages[-1].append(s)

    def _style(self, color, width, dash):
        d = " ".join(f"{q * PT:.3f}" for q in dash)
        self._add("%.3f %.3f %.3f RG %.3f w [%s] 0 d" % (*color, width * PT, d))

    def clip(self, x0, y0, x1, y1):
        self._add(f"q {x0 * PT:.4f} {y0 * PT:.4f} {(x1 - x0) * PT:.4f} {(y1 - y0) * PT:.4f} re W n")

    def unclip(self):
        self._add("Q")

    def path(self, start, curves, color=BLACK, width=0.15, dash=(), close=False):
        """curves holds points for lines and (a, b, end) triples for Bezier curves."""
        self._style(color, width, dash)
        out = [f"{start[0] * PT:.4f} {start[1] * PT:.4f} m"]
        for c in curves:
            pts = c if isinstance(c[0], tuple) else (c,)
            out.append(" ".join(f"{q * PT:.4f}" for p in pts for q in p) + (" c" if len(pts) == 3 else " l"))
        self._add(" ".join(out) + (" s" if close else " S"))

    def text(self, x, y, s, size=3.0, color=BLACK):
        s = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        self._add("BT %.3f %.3f %.3f rg /F1 %.3f Tf %.4f %.4f Td (%s) Tj ET" % (*color, size * PT, x * PT, y * PT, s))

    def save(self, path):
        n = len(self.pages)
        objects = ["<< /Type /Catalog /Pages 2 0 R /ViewerPreferences << /PrintScaling /None >> >>",
                   "<< /Type /Pages /Count %d /Kids [%s] >>" % (n, " ".join(f"{4 + 2 * i} 0 R" for i in range(n))),
                   "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
        for i, page in enumerate(self.pages):
            data = "\n".join(page)
            objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE[0] * PT:.3f} {PAGE[1] * PT:.3f}] "
                           f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>")
            objects.append(f"<< /Length {len(data)} >>\nstream\n{data}\nendstream")
        out, starts = "%PDF-1.4\n", []
        for i, body in enumerate(objects):
            starts.append(len(out))
            out += f"{i + 1} 0 obj\n{body}\nendobj\n"
        table = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{s:010d} 00000 n \n" for s in starts)
        out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{table}\n%%EOF\n"
        with open(path, "w", encoding="latin-1", newline="\n") as f:
            f.write(out)


def panel_shapes():
    """The panel's outline, cutouts and holes: kind, x, z, width, height, corner radius, label."""
    rows = [("rect", 0, P.PANEL_ZC, P.PANEL_W, P.PANEL_H, 0, ""),
            ("rect", P.VFD_X, P.VFD_Z, *P.WINDOW_CUT, "window")]
    rows += [("circle", x, z, d, 0, 0, "") for x, z in P.PANEL_SCREWS for d in (P.M3_CLEAR, P.PANEL_CSK[0])]
    rows += [("circle", x, z, P.VFD_STUD_HOLE_D, 0, 0, "") for x, z in P.VFD_PANEL_STUDS]
    rows += [("circle", P.ENC_X, P.ENC_Z, P.ENC_HOLE_D, 0, 0, "encoder"), ("circle", P.START_X, P.BTN_Z, P.BTN_HOLE_D, 0, 0, "START"),
             ("circle", P.STOP_X, P.BTN_Z, P.BTN_HOLE_D, 0, 0, "STOP"),
             ("circle", P.ESTOP_X, P.ESTOP_Z, P.ESTOP_HOLE_D, 0, 0, "emergency stop"),
             ("circle", *P.GROUND_STUD, P.GROUND_STUD_HOLE_D, 0, 0, "")]
    return rows


def module_shapes():
    """The display module and the parts behind the panel, seen through the panel."""
    bw, bh, _ = P.VFD_BOARD
    gw, gh = P.VFD_GLASS
    nw, nl = P.VFD_NUB
    (sx, sz), (sw, sh, e) = P.VFD_HOLES[1], P.VFD_SLIDE
    return [("rect", P.VFD_X, P.VFD_Z, bw, bh, 0, "board"), ("rect", P.VFD_X, P.VFD_Z, gw, gh, 0, "glass"),
            ("rect", P.VFD_X, P.VFD_Z - gh / 2 - nl / 2, nw, nl, 0, ""),
            ("rect", P.VFD_X, P.VFD_Z, *P.VFD_LIT, 0, "characters")] + [
            ("circle", x, z, P.VFD_HOLE_D, 0, 0, "") for x, z in P.VFD_HOLES] + [
            ("rect", sx, sz + e - sh / 2, sw, sh, 0, ""), ("rect", *P.VFD_SLIDE_STUD, *P.VFD_SLOT, P.VFD_SLOT[1] / 2, "")]


def draw(pdf, shape, at, color, width=0.15, dash=(), cross=True):
    kind, x, z, w, h, r, _ = shape
    if kind == "circle":
        h, r = w, w / 2
    (cx, cy), a, b = at(x, z), w / 2, h / 2
    k = r * (1 - K)
    x0, x1, y0, y1 = cx - a, cx + a, cy - b, cy + b
    if r:
        curves = [(x1 - r, y0), ((x1 - k, y0), (x1, y0 + k), (x1, y0 + r)), (x1, y1 - r), ((x1, y1 - k), (x1 - k, y1), (x1 - r, y1)),
                  (x0 + r, y1), ((x0 + k, y1), (x0, y1 - k), (x0, y1 - r)), (x0, y0 + r), ((x0, y0 + k), (x0 + k, y0), (x0 + r, y0))]
        pdf.path((x0 + r, y0), curves, color, width, dash, close=True)
    else:
        pdf.path((x0, y0), [(x1, y0), (x1, y1), (x0, y1)], color, width, dash, close=True)
    if kind == "circle" and cross:
        q = a + CROSS
        pdf.path((cx - q, cy), [(cx + q, cy)], color, 0.08)
        pdf.path((cx, cy - q), [(cx, cy + q)], color, 0.08)


def scale_bars(pdf, x, y):
    for length, step, dy, label in ((100.0, 10.0, 0.0, "100 mm"), (101.6, 25.4, -10.0, "4 inches")):
        pdf.path((x, y + dy), [(x + length, y + dy)], BLACK, 0.15)
        for i in range(round(length / step) + 1):
            pdf.path((x + i * step, y + dy), [(x + i * step, y + dy + (4 if i * step in (0, length) else 2.5))], BLACK, 0.1)
        pdf.text(x + length + 3, y + dy + 0.5, label)


def write_pdf(path):
    pdf = Pdf()
    # Page 1: the display.
    pdf.page()
    dx, dy = PAGE[0] / 2 - P.VFD_X, 135.0 - P.VFD_Z

    def at(x, z):
        return x + dx, z + dy

    for s in module_shapes():
        draw(pdf, s, at, BLUE, dash=(1.2, 0.8) if s[0] == "rect" else ())
    draw(pdf, ("rect", P.VFD_X, P.VFD_Z, *P.WINDOW_CUT, ""), at, BLACK)
    for x, z in P.VFD_PANEL_STUDS:
        draw(pdf, ("circle", x, z, P.VFD_STUD_HOLE_D, 0, 0, ""), at, RED)
    pdf.text(12, 200, "NUFLOW display template. Seen from the front. Print at 100%, not fit to page.", 4.5)
    pitch = P.VFD_HOLES[1][0] - P.VFD_HOLES[0][0]
    lines = [
        "Check both scale bars with calipers before you use this page.",
        f"Blue: the display module. Board {P.VFD_BOARD[0]:g} x {P.VFD_BOARD[1]:g}, glass {P.VFD_GLASS[0]:g} x {P.VFD_GLASS[1]:g}, "
        f"holes {pitch:.1f} apart and {P.VFD_HOLE_DOWN:g} below the board top.",
        f"The {P.VFD_SPAN:g} width of the characters is measured. The {P.VFD_LIT_H:g} height, and the glass position on the board, are estimates.",
        "Black: the window cut in the panel. Every lit dot must fall inside it.",
        f"Red: the two flush stud holes in the panel, {P.VFD_STUD_HOLE_D:.2f} diameter. The left one sits on the board's left hole.",
        f"The small blue plate at the right carries the right stud. Its slot allows {(P.VFD_SLOT[0] - 3.0) / 2:.1f} of travel each way.",
        "Lay the module's left hole on the left mark. The right hole must be within that travel of its mark."]
    for i, line in enumerate(lines):
        pdf.text(12, 92 - i * 5.5, line, 3.2)
    scale_bars(pdf, 12, 30)
    # Pages 2 and 3: the panel.
    left = P.PANEL_X0 - MARGIN
    joint = 0.0
    for name, x0, x1, page_x in (("left", left, joint + JOIN_OVERLAP / 2, MARGIN),
                                 ("right", joint - JOIN_OVERLAP / 2, P.PANEL_X1 + MARGIN, MARGIN)):
        pdf.page()

        def at(x, z, x0=x0, page_x=page_x):
            return x - x0 + page_x, z - P.PANEL_ZC + 135.0
        pdf.text(12, 200, f"NUFLOW front panel holes, {name} half. Seen from the front. Print at 100%, not fit to page.", 4.5)
        a, b = at(x0, 0)[0], at(x1, 0)[0]
        pdf.clip(a, 60, b, 190)
        for s in panel_shapes():
            draw(pdf, s, at, BLACK)
            if s[6]:
                cx, cy = at(s[1], P.PANEL_Z0)
                pdf.text(cx - len(s[6]) * 0.75, cy - 6, s[6], 3.0)
        top, low = at(joint, P.PANEL_Z1 + 12), at(joint, P.PANEL_Z0 - 12)
        pdf.path(low, [top], RED, 0.15, (3, 2))
        for z in (P.PANEL_Z1 + 8, P.PANEL_Z0 - 8):
            cx, cy = at(joint, z)
            pdf.path((cx - 5, cy), [(cx + 5, cy)], RED, 0.15)
        pdf.unclip()
        pdf.text(12, 80, "Join the two pages at the red dashed line. Match the short red marks and the panel outline.", 3.2)
        pdf.text(12, 74.5, f"Panel face {P.PANEL_W:.1f} x {P.PANEL_H:.1f}. The width comes from published and estimated oven sizes.", 3.2)
        pdf.text(12, 69, f"Corner holes: {P.M3_CLEAR} through. The outer circle is the {P.PANEL_CSK[0]} countersink on the front face, 90 degrees, for M3 flat-head socket screws.", 3.2)
        scale_bars(pdf, 12, 45)
    pdf.save(path)


def write_svg(path):
    pad, foot = 10.0, 30.0
    w, h = P.PANEL_W + 2 * pad, P.PANEL_H + 2 * pad + foot
    rows = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">',
            "<title>NUFLOW front panel hole template, true size, seen from the front</title>"]

    def at(x, z):
        return x - P.PANEL_X0 + pad, P.PANEL_Z1 - z + pad

    for color, dash, shapes in (("#0059CC", "1.2 0.8", module_shapes()), ("#000", "none", panel_shapes())):
        rows.append(f'<g fill="none" stroke="{color}" stroke-width="0.15" stroke-dasharray="{dash}">')
        for kind, x, z, sw, sh, r, _ in shapes:
            cx, cy = at(x, z)
            if kind == "circle":
                q = sw / 2 + CROSS
                rows.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{sw / 2:.3f}"/>')
                rows.append(f'<path stroke-width="0.08" d="M{cx - q:.3f} {cy:.3f}h{2 * q:.3f}M{cx:.3f} {cy - q:.3f}v{2 * q:.3f}"/>')
            else:
                rows.append(f'<rect x="{cx - sw / 2:.3f}" y="{cy - sh / 2:.3f}" width="{sw:.3f}" height="{sh:.3f}" rx="{r:.3f}"/>')
        rows.append("</g>")
    y = P.PANEL_H + 2 * pad + 8
    ticks = "".join(f"M{pad + 10 * i} {y}v-3" for i in range(11))
    rows += [f'<path fill="none" stroke="#000" stroke-width="0.15" d="M{pad} {y}h100{ticks}"/>',
             f'<text x="{pad + 103}" y="{y}" font-family="Helvetica" font-size="3.5">100 mm. Print at 100% and check this bar</text>', "</svg>"]
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


if __name__ == "__main__":
    folder = os.path.join(P.OUT, "artwork")
    os.makedirs(folder, exist_ok=True)
    write_pdf(os.path.join(folder, "panel_template.pdf"))
    write_svg(os.path.join(folder, "panel_template.svg"))
    print(f"template: written to {folder}")
