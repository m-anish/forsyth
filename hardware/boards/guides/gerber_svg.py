"""Gerber and Excellon to SVG, for the bring-up guides' board drawings.

Reads the gerber zip JLC was sent, so the drawings show the copper, mask and silk
that are really on the board. Covers what EasyEDA Pro's exporter writes: format
FSLAX45 in mm, circle / rect / obround / RoundRect-macro apertures, D01/D02/D03,
G01/G02/G03 with G75, and G36/G37 regions. Anything else is skipped.

    board = Board.from_zip("hardware/fab/board-b/board-b-rev0-gerber-2026-11-13.zip")
    svg = board.svg(side="top")       # an <g> in board mm, y up flipped to SVG y down

Coordinates stay in board millimetres. `side="back"` mirrors x, so the drawing is
the back as you see it when you turn the board over left to right.
"""
import math
import re
import zipfile

LAYERS = {
    "outline": "BoardOutlineLayer",
    "top_mask": "TopSolderMaskLayer",
    "bot_mask": "BottomSolderMaskLayer",
    "top_silk": "TopSilkscreenLayer",
    "bot_silk": "BottomSilkscreenLayer",
    "top_copper": "TopLayer",
    "bot_copper": "BottomLayer",
}


class Aperture:
    def __init__(self, kind, w, h=None, r=0.0):
        self.kind, self.w, self.h, self.r = kind, w, (h if h is not None else w), r


def _apertures(text):
    aps = {}
    for code, body in re.findall(r"%ADD(\d+)([^*]+)\*%", text):
        name, _, params = body.partition(",")
        p = [float(v) for v in params.split("X")] if params else []
        if name == "C":
            aps[int(code)] = Aperture("C", p[0])
        elif name in ("R", "O"):
            aps[int(code)] = Aperture(name, p[0], p[1])
        elif name == "RoundRect":
            # $1 rounding diameter, then four corner centres (two given, two mirrored)
            d, xs, ys = p[0], [abs(p[1]), abs(p[3])], [abs(p[2]), abs(p[4])]
            aps[int(code)] = Aperture("RR", 2 * max(xs) + d, 2 * max(ys) + d, d / 2)
    return aps


def parse_gerber(text):
    """Returns a list of primitives in board mm:
    ('flash', x, y, ap) ('line', x1, y1, x2, y2, w) ('arc', x1, y1, x2, y2, cx, cy, ccw, w)
    ('region', [[(x, y, arc-or-None), ...], ...])"""
    aps = _apertures(text)
    out, x, y, ap, mode = [], 0.0, 0.0, None, "G01"
    region, contour = None, None
    for blk in text.replace("\n", "").split("*"):
        if not blk or blk.startswith("%") or blk.startswith("G04"):
            continue
        m = re.match(r"G54D(\d+)$|D(\d{2,})$", blk)
        if m and int(m.group(1) or m.group(2)) >= 10:
            ap = aps.get(int(m.group(1) or m.group(2)))
            continue
        if blk == "G36":
            region, contour = [], None
            continue
        if blk == "G37":
            if contour:
                region.append(contour)
            out.append(("region", region))
            region = contour = None
            continue
        g = re.match(r"G0?([123])", blk)
        if g:
            mode = "G0" + g.group(1)
        coords = dict((k, int(v) / 1e5) for k, v in re.findall(r"([XYIJ])(-?\d+)", blk))
        d = re.search(r"D0?([123])$", blk)
        if not d:
            continue
        nx, ny = coords.get("X", x), coords.get("Y", y)
        op = d.group(1)
        if op == "2":
            if region is not None:
                if contour:
                    region.append(contour)
                contour = [(nx, ny, None)]
        elif op == "1":
            arc = None
            if mode in ("G02", "G03"):
                arc = (x + coords.get("I", 0.0), y + coords.get("J", 0.0), mode == "G03")
            if region is not None:
                if contour is None:
                    contour = [(x, y, None)]
                contour.append((nx, ny, arc))
            elif ap is not None:
                if arc:
                    out.append(("arc", x, y, nx, ny, arc[0], arc[1], arc[2], ap.w))
                else:
                    out.append(("line", x, y, nx, ny, ap.w))
        elif op == "3" and ap is not None:
            out.append(("flash", nx, ny, ap))
        x, y = nx, ny
    return out


def parse_drill(text):
    """Returns [(x, y, d)] for holes and [(x1, y1, x2, y2, d)] for routed slots."""
    tools, holes, slots, d = {}, [], [], None
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"T(\d+)C([\d.]+)$", line)
        if m:
            tools[int(m.group(1))] = float(m.group(2))
            continue
        m = re.match(r"T(\d+)$", line)
        if m:
            d = tools.get(int(m.group(1)))
            continue
        m = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?$", line)
        if m and d:
            if m.group(3):
                slots.append(tuple(float(v) for v in m.groups()) + (d,))
            else:
                holes.append((float(m.group(1)), float(m.group(2)), d))
    return holes, slots


class Board:
    def __init__(self, files):
        self.layers = {}
        for key, tag in LAYERS.items():
            for name, text in files.items():
                if tag in name and name.lower().startswith("gerber_"):
                    self.layers[key] = parse_gerber(text)
        self.holes, self.slots = [], []
        for name, text in files.items():
            if name.upper().endswith(".DRL") and "Via" not in name:
                h, s = parse_drill(text)
                self.holes += h
                self.slots += s
        xs = [p[1] for p in self.layers["outline"] if p[0] == "line"] + \
             [p[3] for p in self.layers["outline"] if p[0] == "line"]
        ys = [p[2] for p in self.layers["outline"] if p[0] == "line"] + \
             [p[4] for p in self.layers["outline"] if p[0] == "line"]
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        self.w, self.h = self.x1 - self.x0, self.y1 - self.y0

    @classmethod
    def from_zip(cls, path):
        with zipfile.ZipFile(path) as z:
            return cls({n: z.read(n).decode("ascii", "replace") for n in z.namelist()})

    # ------------------------------------------------------------ coordinates
    def tx(self, x, y, side="top"):
        """Board mm to drawing mm (origin top-left of the outline, y down)."""
        sx = (self.x1 - x) if side == "back" else (x - self.x0)
        return sx, self.y1 - y

    def _f(self, v):
        return ("%.3f" % v).rstrip("0").rstrip(".")

    def _pt(self, x, y, side):
        a, b = self.tx(x, y, side)
        return "%s %s" % (self._f(a), self._f(b))

    def _arc_cmd(self, x1, y1, x2, y2, cx, cy, ccw, side):
        r = math.hypot(x1 - cx, y1 - cy)
        a1, a2 = math.atan2(y1 - cy, x1 - cx), math.atan2(y2 - cy, x2 - cx)
        span = (a2 - a1) % (2 * math.pi) if ccw else (a1 - a2) % (2 * math.pi)
        if span < 1e-6:
            span = 2 * math.pi
        # y flip reverses the turn; a back-side mirror reverses it again
        sweep = 1 if ccw else 0
        if side == "back":
            sweep = 1 - sweep
        if span >= 2 * math.pi - 1e-6:   # full circle: two halves
            mx, my = 2 * cx - x1, 2 * cy - y1
            return "A %s %s 0 1 %d %s A %s %s 0 1 %d %s" % (
                self._f(r), self._f(r), sweep, self._pt(mx, my, side),
                self._f(r), self._f(r), sweep, self._pt(x2, y2, side))
        return "A %s %s 0 %d %d %s" % (self._f(r), self._f(r), 1 if span > math.pi else 0,
                                        sweep, self._pt(x2, y2, side))

    # ------------------------------------------------------------- primitives
    def flash_svg(self, x, y, ap, side, cls):
        cx, cy = self.tx(x, y, side)
        f = self._f
        if ap.kind == "C":
            return '<circle class="%s" cx="%s" cy="%s" r="%s"/>' % (cls, f(cx), f(cy), f(ap.w / 2))
        r = min(ap.w, ap.h) / 2 if ap.kind == "O" else ap.r
        return '<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (
            cls, f(cx - ap.w / 2), f(cy - ap.h / 2), f(ap.w), f(ap.h), f(r))

    def layer_svg(self, key, side, cls, flashes=True, strokes=True, regions=True):
        out = []
        mids = [((a + c) / 2, (b + d) / 2) for a, b, c, d, _ in self.slots]
        for p in self.layers.get(key, []):
            if p[0] == "flash" and flashes:
                # EasyEDA writes a slot's mask opening as an obround turned 90 degrees from
                # the routed slot; the drill file is the real cut, so draw slots from that.
                if any(abs(p[1] - mx) < 0.5 and abs(p[2] - my) < 0.5 for mx, my in mids):
                    continue
                out.append(self.flash_svg(p[1], p[2], p[3], side, cls))
            elif p[0] == "line" and strokes:
                out.append('<path class="%s" d="M %s L %s" stroke-width="%s"/>' % (
                    cls, self._pt(p[1], p[2], side), self._pt(p[3], p[4], side), self._f(p[5])))
            elif p[0] == "arc" and strokes:
                out.append('<path class="%s" d="M %s %s" stroke-width="%s"/>' % (
                    cls, self._pt(p[1], p[2], side),
                    self._arc_cmd(p[1], p[2], p[3], p[4], p[5], p[6], p[7], side), self._f(p[8])))
            elif p[0] == "region" and regions:
                d = []
                for c in p[1]:
                    d.append("M " + self._pt(c[0][0], c[0][1], side))
                    for i in range(1, len(c)):
                        px, py, arc = c[i]
                        if arc:
                            d.append(self._arc_cmd(c[i - 1][0], c[i - 1][1], px, py,
                                                   arc[0], arc[1], arc[2], side))
                        else:
                            d.append("L " + self._pt(px, py, side))
                    d.append("Z")
                out.append('<path class="%s fill" d="%s"/>' % (cls, " ".join(d)))
        return "\n".join(out)

    def outline_svg(self, side, cls="outline"):
        # lines and corner arcs in file order; dropping the arcs and joining line ends
        # would cut each rounded corner with a diagonal and skew the edges
        d = []
        for p in self.layers["outline"]:
            if p[0] not in ("line", "arc"):
                continue
            if not d:
                d.append("M " + self._pt(p[1], p[2], side))
            if p[0] == "line":
                d.append("L " + self._pt(p[3], p[4], side))
            else:
                d.append(self._arc_cmd(p[1], p[2], p[3], p[4], p[5], p[6], p[7], side))
        return '<path class="%s" d="%s Z"/>' % (cls, " ".join(d))

    def holes_svg(self, side, cls="hole"):
        out = []
        for x, y, d in self.holes:
            cx, cy = self.tx(x, y, side)
            out.append('<circle class="%s" cx="%s" cy="%s" r="%s"/>' % (
                cls, self._f(cx), self._f(cy), self._f(d / 2)))
        for x1, y1, x2, y2, d in self.slots:
            seg = (self._pt(x1, y1, side), self._pt(x2, y2, side))
            out.append('<path class="%s slot-edge" d="M %s L %s" stroke-width="%s"/>' % (
                (cls,) + seg + (self._f(d),)))
            out.append('<path class="%s slot" d="M %s L %s" stroke-width="%s"/>' % (
                (cls,) + seg + (self._f(d - 0.2),)))
        return "\n".join(out)

    def svg(self, side="top", silk=True, copper=False):
        """The board as one <g>: outline, optional copper, mask openings (the pads), silk,
        holes. Classes (style them in the page's CSS): outline, cu, pad, silk, hole."""
        mask = "top_mask" if side == "top" else "bot_mask"
        parts = ['<g class="board %s">' % side, self.outline_svg(side, "outline")]
        if copper:
            parts.append(self.layer_svg("top_copper" if side == "top" else "bot_copper", side, "cu"))
        parts.append(self.layer_svg(mask, side, "pad", strokes=False, regions=False))
        if silk:
            parts.append(self.layer_svg("top_silk" if side == "top" else "bot_silk", side, "silk"))
        parts.append(self.holes_svg(side))
        parts.append("</g>")
        return "\n".join(parts)
