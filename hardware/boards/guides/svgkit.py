"""svgkit.py — tiny helpers for drawing guide figures as SVG that survive a black-and-white print.

Every meaning is carried by a shape, a line style, a hatch or a word, never by colour alone.
Shared by the board bring-up guides (coordinator_figs.py, and Board B's if it wants them).
"""
from xml.sax.saxutils import escape

FONT = "Helvetica, Arial, sans-serif"
INK = "#111"
GREY = "#777"
LIGHT = "#bbb"

DEFS = """<defs>
<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <rect width="6" height="6" fill="#fff"/><line x1="0" y1="0" x2="0" y2="6" stroke="#555" stroke-width="1.2"/></pattern>
<pattern id="hatch2" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
  <rect width="5" height="5" fill="#fff"/><line x1="0" y1="0" x2="0" y2="5" stroke="#999" stroke-width="0.9"/></pattern>
<pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse">
  <rect width="5" height="5" fill="#fff"/><circle cx="2.5" cy="2.5" r="0.9" fill="#666"/></pattern>
<pattern id="cross" width="7" height="7" patternUnits="userSpaceOnUse">
  <rect width="7" height="7" fill="#fff"/><path d="M0 0L7 7M7 0L0 7" stroke="#aaa" stroke-width="0.7"/></pattern>
<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M0 0L10 5L0 10z" fill="#111"/></marker>
<marker id="arrs" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
  <path d="M0 0L10 5L0 10z" fill="#111"/></marker>
</defs>"""


def svg(w, h, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" width="%g" height="%g" '
            'font-family="%s" font-size="12" fill="%s">%s<rect width="%g" height="%g" fill="#fff"/>%s</svg>'
            % (w, h, w, h, FONT, INK, DEFS, w, h, body))


def text(x, y, s, size=12, anchor="start", weight="normal", style="", fill=INK, halo=False, rotate=None, mono=False):
    lines = s.split("\n") if isinstance(s, str) else s
    out = []
    tr = ' transform="rotate(%g %g %g)"' % (rotate, x, y) if rotate is not None else ""
    fam = ' font-family="Menlo, Courier New, monospace"' if mono else ""
    halo_attr = ' stroke="#fff" stroke-width="3.2" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    for i, ln in enumerate(lines):
        w = weight
        if ln.startswith("**") and ln.endswith("**"):
            ln, w = ln[2:-2], "bold"
        out.append('<text x="%g" y="%g" font-size="%g" text-anchor="%s" font-weight="%s"%s%s%s fill="%s"%s>%s</text>'
                   % (x, y + i * size * 1.22, size, anchor, w, ' font-style="%s"' % style if style else "",
                      fam, halo_attr, fill, tr, escape(ln)))
    return "".join(out)


def box(x, y, w, h, title="", sub="", fill="#fff", dash=False, sw=1.6, r=4, size=12, subsize=10.5, align="middle",
        weight="bold"):
    d = ' stroke-dasharray="6 3"' if dash else ""
    out = ['<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
           % (x, y, w, h, r, fill, INK, sw, d)]
    lines_t = title.split("\n") if title else []
    lines_s = sub.split("\n") if sub else []
    total = len(lines_t) * size * 1.2 + len(lines_s) * subsize * 1.2
    cy = y + h / 2 - total / 2 + size * 0.9
    tx = x + w / 2 if align == "middle" else x + 6
    for ln in lines_t:
        out.append(text(tx, cy, ln, size, align, weight))
        cy += size * 1.2
    for ln in lines_s:
        out.append(text(tx, cy, ln, subsize, align, "normal", fill="#333"))
        cy += subsize * 1.2
    return "".join(out)


def line(pts, sw=2.2, dash=False, arrow=False, color=INK, start_arrow=False):
    d = "M" + " L".join("%g %g" % p for p in pts)
    da = ' stroke-dasharray="7 4"' if dash is True else (' stroke-dasharray="%s"' % dash if dash else "")
    me = ' marker-end="url(#arr)"' if arrow else ""
    ms = ' marker-start="url(#arr)"' if start_arrow else ""
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linejoin="round"%s%s%s/>'
            % (d, color, sw, da, me, ms))


def dot(x, y, r=3.2):
    return '<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (x, y, r, INK)


def tp(x, y, label=None):
    """Test point: a ringed cross, with 'TP' so it reads without the legend."""
    s = ('<circle cx="%g" cy="%g" r="6" fill="#fff" stroke="%s" stroke-width="1.5"/>'
         '<path d="M%g %gL%g %gM%g %gL%g %g" stroke="%s" stroke-width="1.3"/>'
         % (x, y, INK, x - 4, y - 4, x + 4, y + 4, x - 4, y + 4, x + 4, y - 4, INK))
    if label:
        s += text(x + 9, y + 4, label, 9.5, weight="bold")
    return s


def chip(x, y, s, inverse=True, size=10):
    """A small label chip: black with white text (inverse) or outlined."""
    w = len(s) * size * 0.62 + 10
    if inverse:
        return ('<rect x="%g" y="%g" width="%g" height="%g" rx="2.5" fill="%s"/>' % (x, y, w, size + 6, INK)
                + text(x + w / 2, y + size + 1.5, s, size, "middle", "bold", fill="#fff"))
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="2.5" fill="#fff" stroke="%s" stroke-width="1.2"/>'
            % (x, y, w, size + 6, INK) + text(x + w / 2, y + size + 1.5, s, size, "middle", "bold"))


def callout(px, py, lx, ly, label, size=11, anchor=None, bubble=None):
    """Leader line from a point on the drawing (px, py) to a label at (lx, ly), with a dot at the point."""
    if anchor is None:
        anchor = "end" if lx < px else "start"
    out = [line([(px, py), (lx, ly)], sw=0.9), '<circle cx="%g" cy="%g" r="2.2" fill="%s"/>' % (px, py, INK)]
    tx = lx - 3 if anchor == "end" else lx + 3
    out.append(text(tx, ly + size * 0.35, label, size, anchor, "bold", halo=True))
    return "".join(out)


def write(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
