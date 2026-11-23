"""Figures for board-b-bringup.md, drawn as SVG for black-and-white printing.

The board views come from the gerber zip JLC was sent (gerber_svg.py), so pads,
outline and silkscreen are the real ones. Callouts carry their meaning in words,
pin numbers, line styles and hatching, never in colour alone.
"""
import os

from gerber_svg import Board

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GERBERS = os.path.join(REPO, "hardware/fab/board-b/board-b-rev0-gerber-2026-11-13.zip")
PT = 0.3528                     # mm per point

_board = None


def board():
    global _board
    if _board is None:
        _board = Board.from_zip(GERBERS)
    return _board


STYLE = """<style>
.bb .outline { fill: #fff; stroke: #000; stroke-width: 0.35; }
.bb .pad { fill: #d0d0d0; stroke: #555; stroke-width: 0.06; }
.bb .cu { fill: none; stroke: #e2e2e2; stroke-linecap: round; }
.bb .cu.fill { fill: #ececec; stroke: none; }
.bb .silk { fill: none; stroke: #8a8a8a; stroke-linecap: round; stroke-linejoin: round; }
.bb .silk.fill { fill: #8a8a8a; stroke: none; }
.bb .hole { fill: #fff; stroke: #333; stroke-width: 0.08; }
.bb .hole.slot-edge { fill: none; stroke: #000; stroke-linecap: round; }
.bb .hole.slot { fill: none; stroke: #fff; stroke-linecap: round; }
.bb .hand { fill: url(#hatch); stroke: #000; stroke-width: 0.25; }
.bb .jlc { fill: none; stroke: #000; stroke-width: 0.25; stroke-dasharray: 0.6 0.4; }
.bb .dnp { fill: none; stroke: #000; stroke-width: 0.2; stroke-dasharray: 0.25 0.35; }
.bb .rail { fill: url(#dots); stroke: none; }
.bb .lead { fill: none; stroke: #000; stroke-width: 0.22; }
.bb .dot { fill: #000; }
.bb text { font-family: "IBM Plex Sans", Helvetica, Arial, sans-serif; fill: #000; }
.bb text.b { font-weight: 600; }
.bb text.m { font-family: "IBM Plex Mono", Menlo, monospace; }
.bb .box { fill: #fff; stroke: #000; stroke-width: 0.25; }
.bb .box.heavy { stroke-width: 0.6; }
.bb .box.soft { fill: #f2f2f2; }
.bb .wire { fill: none; stroke: #000; stroke-width: 0.45; }
.bb .wire.braid { stroke-dasharray: 1.4 0.8; stroke-width: 0.6; }
.bb .wire.thin { stroke-width: 0.3; }
.bb .arrow { fill: none; stroke: #000; stroke-width: 0.35; marker-end: url(#ah); }
.bb .arrow.fail { stroke-dasharray: 1 0.7; }
.bb .pin1 { fill: #000; }
</style>"""

DEFS = """<defs>
<pattern id="hatch" width="0.7" height="0.7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <rect width="0.7" height="0.7" fill="#fff"/><line x1="0" y1="0" x2="0" y2="0.7" stroke="#000" stroke-width="0.28"/></pattern>
<pattern id="dots" width="0.9" height="0.9" patternUnits="userSpaceOnUse">
  <circle cx="0.45" cy="0.45" r="0.16" fill="#000"/></pattern>
<marker id="ah" viewBox="0 0 6 6" refX="5.5" refY="3" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
  <path d="M0 0 L6 3 L0 6 z" fill="#000"/></marker>
</defs>"""


def svg(vb, width_mm, body):
    x, y, w, h = vb
    return ('<svg xmlns="http://www.w3.org/2000/svg" class="bb" viewBox="%g %g %g %g" width="%gmm" '
            'height="%gmm">%s%s%s</svg>') % (x, y, w, h, width_mm, width_mm * h / w, STYLE, DEFS, body)


class Pen:
    """Text and callouts at a fixed print scale: sizes are given in points on paper."""

    def __init__(self, scale):
        self.s = scale                      # paper mm per drawing unit
        self.parts = []

    def u(self, pt):                        # points on paper -> drawing units
        return pt * PT / self.s

    def text(self, x, y, s, pt=7.5, anchor="start", cls="", lines=None):
        lines = lines or [s]
        lh = self.u(pt) * 1.22
        out = ['<text x="%.2f" y="%.2f" font-size="%.3f" text-anchor="%s" class="%s">' % (
            x, y, self.u(pt), anchor, cls)]
        for i, ln in enumerate(lines):
            out.append('<tspan x="%.2f" dy="%.3f">%s</tspan>' % (x, 0 if i == 0 else lh, ln))
        out.append("</text>")
        self.parts.append("".join(out))

    def label(self, tx, ty, x, y, lines=None, anchor="start", pt=7.2, bold_first=True):
        """A leader from (tx, ty) on the drawing to a text block at (x, y)."""
        self.parts.append('<circle class="dot" cx="%.2f" cy="%.2f" r="%.2f"/>' % (tx, ty, self.u(1.6)))
        ex = x - self.u(2) if anchor == "start" else x + self.u(2)
        self.parts.append('<path class="lead" d="M %.2f %.2f L %.2f %.2f" stroke-width="%.3f"/>' % (
            tx, ty, ex, y - self.u(pt) * 0.35, self.u(0.6)))
        lh = self.u(pt) * 1.22
        for i, ln in enumerate(lines):
            cls = "b" if (i == 0 and bold_first) else ""
            self.parts.append('<text x="%.2f" y="%.2f" font-size="%.3f" text-anchor="%s" class="%s">%s</text>' % (
                x, y + i * lh, self.u(pt), anchor, cls, ln))

    def raw(self, s):
        self.parts.append(s)

    def body(self):
        return "".join(self.parts)


def _pads(layer, x0, x1, y0, y1):
    return [p for p in board().layers[layer]
            if p[0] == "flash" and x0 <= p[1] <= x1 and y0 <= p[2] <= y1]


def _mark(layer, side, box, cls):
    b = board()
    return "".join(b.flash_svg(p[1], p[2], p[3], side, cls) for p in _pads(layer, *box))


def _rect(side, x0, y0, x1, y1, cls):
    b = board()
    ax, ay = b.tx(x0, y0, side)
    bx, by = b.tx(x1, y1, side)
    return '<rect class="%s" x="%.2f" y="%.2f" width="%.2f" height="%.2f"/>' % (
        cls, min(ax, bx), min(ay, by), abs(bx - ax), abs(by - ay))


# ---------------------------------------------------------------- board views

def board_front():
    b, side = board(), "top"
    W = 140.0
    vb = (-40, -12, W, 92)
    width = 180
    p = Pen(width / W)
    p.raw(b.svg(side))
    # rail keep-outs: the strips to rest the board on
    p.raw(_rect(side, 0, 0, 2.5, 70, "rail") + _rect(side, 55.5, 0, 58, 70, "rail"))
    # hand-soldered pads, hatched
    p.raw(_mark("top_mask", side, (4, 19, 57, 66), "hand"))          # J2
    p.raw(_mark("top_mask", side, (5, 25, 9, 10.5), "hand"))          # J1
    # DNP footprints, dotted outline
    p.raw(_rect(side, 41.8, 58.5, 52.2, 65.4, "dnp"))                 # J5
    p.raw(_rect(side, 36.5, 7.9, 47.5, 10.1, "dnp"))                  # R7 R8
    # JLC-fitted parts, dashed frame
    p.raw(_rect(side, 27.6, 65.6, 30.4, 67.4, "jlc"))                 # U1
    p.raw(_rect(side, 43.0, 53.0, 47.0, 58.0, "jlc"))                 # U2
    # pin-1 dots
    for (x, y) in ((23.75, 9.65), (15.0, 65.2), (28.0, 67.4), (43.3, 58.4)):
        cx, cy = b.tx(x, y, side)
        p.raw('<circle class="pin1" cx="%.2f" cy="%.2f" r="0.55"/>' % (cx, cy))
    t = b.tx
    # left-hand callouts
    x, y = t(15.0, 62.1, side)
    p.label(x, y - 3.4, -3, 2, anchor="end", lines=["J2  PH-5 SMD, vertical  (YOU)", "pin 1 = VBAT, right end, by the", "silk triangle; 5 legs + 2 tabs"])
    x, y = t(2.5, 40, side)
    p.label(x - 1.2, y, -3, 28, anchor="end", lines=["Rest the board here", "2.5 mm rail keep-out strips,", "bare on both sides (dotted)"])
    x, y = t(23.75, 9.65, side)
    p.label(x, y, -3, 54, anchor="end", lines=["J1  XH-8 right-angle  (YOU)", "fit from this side; pin 1 = VBAT", "at the RIGHT end; solder on the back"])
    x, y = t(15, 1.0, side)
    p.raw('<path class="arrow" d="M %.2f %.2f L %.2f %.2f" stroke-width="0.5"/>' % (x, y - 4, x, y + 6.5))
    p.text(x + 2, y + 6, "J1's mouth points out of the bottom edge", pt=7.2)
    # right-hand callouts
    x, y = t(28.3, 66.9, side)
    p.label(x, y, 62, -6, ["U1  SHT40  (JLC)", "pin 1 top left (black dot)", "on the slotted tongue:", "never press or rest on it"])
    x, y = t(43.9, 57.4, side)
    p.label(x, y, 62, 13, ["U2  MS5607  (JLC)", "pin 1 top left, by silk “1”", "keep flux and solvent off"])
    x, y = t(47, 62, side)
    p.label(x + 4.5, y, 62, 30, ["J5  fallback pads", "leave empty (DNP)"])
    x, y = t(42, 9, side)
    p.label(x, y, 62, 66, ["R7, R8", "leave empty (DNP)"])
    x, y = t(12, 14, side)
    p.label(x, y, 62, 50, ["R1 SDA, R2 SCL pull-ups", "10 k to VBAT (JLC)"])
    # legend
    lg = 80.5
    p.raw('<rect class="hand" x="-38" y="%.1f" width="3" height="2.2"/>' % lg)
    p.text(-34, lg + 1.8, "you solder these pads", pt=7)
    p.raw('<rect class="jlc" x="-5" y="%.1f" width="3" height="2.2"/>' % lg)
    p.text(-1, lg + 1.8, "JLC-fitted part", pt=7)
    p.raw('<rect class="dnp" x="27" y="%.1f" width="3" height="2.2"/>' % lg)
    p.text(31, lg + 1.8, "leave empty", pt=7)
    p.raw('<circle class="pin1" cx="55.5" cy="%.1f" r="0.8"/>' % (lg + 1.1))
    p.text(57.5, lg + 1.8, "pin 1", pt=7)
    p.text(29, -9.3, "FRONT (component side), bottom edge towards you", pt=8, anchor="middle", cls="b")
    return svg(vb, width, p.body())


def board_back():
    b, side = board(), "back"
    W = 140.0
    vb = (-40, -12, W, 92)
    width = 180
    p = Pen(width / W)
    p.raw(b.svg(side))
    p.raw(_rect(side, 0, 0, 2.5, 70, "rail") + _rect(side, 55.5, 0, 58, 70, "rail"))
    p.raw(_mark("bot_mask", side, (45, 52, 16, 23), "hand"))          # J3
    p.raw(_rect(side, 38, 3.8, 54.2, 9.4, "dnp"))                     # J4
    t = b.tx
    # J1 pin numbers seen from the back
    for n, x in enumerate((23.75, 21.248, 18.749, 16.25, 13.75, 11.248, 8.749, 6.25), start=1):
        cx, cy = t(x, 9.65, side)
        p.text(cx, cy + 3.2, str(n), pt=6.5, anchor="middle", cls="b m")
    x, y = t(23.75, 9.65, side)
    p.raw('<circle class="pin1" cx="%.2f" cy="%.2f" r="0.55"/>' % (x, y))
    p.label(x, y + 4.3, 62, 72, ["J1 solder side", "from the back, pin 1 (VBAT)", "is at the LEFT end"])
    # J3 pad 1 dot
    x, y = t(46.625, 16.885, side)
    p.raw('<circle class="pin1" cx="%.2f" cy="%.2f" r="0.5"/>' % (x - 1.6, y + 0.9))
    x, y = t(48.4, 19.4, side)
    p.label(x - 2.5, y, -3, 44, anchor="end", lines=["J3  2x5 1.27 mm socket  (YOU)", "on THIS side; pad 1 bottom right", "(black dot); pad map in Figure 4"])
    x, y = t(29, 31, side)
    p.label(x, y, 62, 30, ["PMS7003 outline (silk)", "label face to the board,", "vents to the bottom edge"])
    x, y = t(29, 11, side)
    p.label(x + 2, y, 62, 52, ["TIE1, TIE2 slots", "cable tie round the PMS"])
    x, y = t(46, 6.5, side)
    p.label(x, y, -3, 66, anchor="end", lines=["J4  PicoBlade", "leave empty (PMS5003 only)"])
    x, y = t(57, 40, side)
    p.label(x + 1.2, y, -3, 18, anchor="end", lines=["Rail strips again:", "rest on these, not on J1"])
    lg = 80.5
    p.raw('<rect class="hand" x="-38" y="%.1f" width="3" height="2.2"/>' % lg)
    p.text(-34, lg + 1.8, "you solder these pads", pt=7)
    p.raw('<rect class="dnp" x="-5" y="%.1f" width="3" height="2.2"/>' % lg)
    p.text(-1, lg + 1.8, "leave empty", pt=7)
    p.raw('<circle class="pin1" cx="27" cy="%.1f" r="0.8"/>' % (lg + 1.1))
    p.text(29, lg + 1.8, "pin 1 / pad 1", pt=7)
    p.text(29, -9.3, "BACK, turned over left to right, bottom edge still towards you", pt=8, anchor="middle", cls="b")
    return svg(vb, width, p.body())


# ---------------------------------------------------------------- J3 detail

J3 = {1: ("5V_AQI", 2), 2: ("5V_AQI", 1), 3: ("GND", 4), 4: ("GND", 3), 5: ("NC", 6),
      6: ("PMS_RESET", 5), 7: ("NC", 8), 8: ("PMS_RX", 7), 9: ("PMS_SET", 10), 10: ("PMS_TX", 9)}
J3_J1 = {1: "J1.6", 2: "J1.6", 3: "J1.2", 4: "J1.2", 6: "R7", 8: "J1.7", 9: "R8", 10: "J1.8"}


def j3_map():
    """J3 seen from the back: odd pads in the right column, pad 1 at the bottom."""
    W, H = 170, 74
    p = Pen(1.0)
    pw, ph, pitch = 11, 5.4, 7.2
    xl, xr = 66, 93               # left (even) and right (odd) pad columns
    y0 = 58                       # bottom row
    p.raw('<rect class="box soft" x="%g" y="%g" width="%g" height="%g" rx="1"/>' % (
        xl - 3, y0 - 4 * pitch - 5, xr + pw - xl + 6, 4 * pitch + ph + 10))
    for k in range(5):
        y = y0 - k * pitch
        for pad, x, anchor, tx in ((2 * k + 2, xl, "end", xl - 5), (2 * k + 1, xr, "start", xr + pw + 5)):
            net, pin = J3[pad]
            cls = "hand" if net not in ("NC",) else "box"
            p.raw('<rect class="%s" x="%g" y="%g" width="%g" height="%g" rx="0.6"/>' % (cls, x, y, pw, ph))
            p.raw('<rect class="box" x="%g" y="%g" width="%g" height="%g" rx="0.4"/>' % (x + pw / 2 - 2.6, y + 0.9, 5.2, ph - 1.8))
            p.text(x + pw / 2, y + ph / 2 + 1.2, str(pad), pt=8.5, anchor="middle", cls="b m")
            dest = J3_J1.get(pad, "nothing")
            p.text(tx, y + ph / 2 - 0.4, "%s" % net, pt=8, anchor=anchor, cls="b")
            p.text(tx, y + ph / 2 + 3.3, "PMS pin %d → %s" % (pin, dest), pt=6.8, anchor=anchor)
    p.raw('<circle class="pin1" cx="%g" cy="%g" r="1.1"/>' % (xr + pw + 1.2, y0 + ph + 2.2))
    p.text(xr + pw + 3, y0 + ph + 3.2, "pad 1 (silk dash)", pt=7)
    p.raw('<path class="arrow" d="M 160 22 L 160 64"/>')
    p.text(158, 16, "towards the", pt=7.2, anchor="end")
    p.text(158, 19.5, "bottom edge (J1)", pt=7.2, anchor="end")
    p.text(2, 6, "J3 from the BACK", pt=9, cls="b")
    p.text(2, 11, "Odd pads: right column, 1 at the bottom.", pt=7.2)
    p.text(2, 15, "Even pads: left column, 2 at the bottom.", pt=7.2)
    p.text(2, 19, "Pads are wired by position: the sensor lands", pt=7.2)
    p.text(2, 23, "mirrored, so PMS pin n meets the pad one", pt=7.2)
    p.text(2, 27, "column over. Hatched = connected.", pt=7.2)
    return svg((0, 0, W, H), 150, p.body())


def pms_side():
    """Side elevation: board, socket on the back, PMS7003 below, foam in the gap."""
    W, H = 170, 62
    p = Pen(1.0)
    y_board = 20
    p.raw('<rect class="box heavy" x="10" y="%g" width="130" height="3.2"/>' % y_board)
    p.text(142, y_board + 2.6, "Board B (1.6 mm)", pt=7.5, cls="b")
    p.text(34, y_board - 2, "FRONT: U1, U2, J2 and J1 are on this side", pt=7)
    # J1 on top near the left end, through-hole
    p.raw('<rect class="box" x="12" y="%g" width="14" height="6" />' % (y_board - 6))
    p.text(19, y_board - 7.5, "J1", pt=7, anchor="middle", cls="b")
    # J3 socket on the back
    sx = 104
    p.raw('<rect class="hand" x="%g" y="%g" width="9" height="8.6"/>' % (sx, y_board + 3.2))
    p.text(sx + 11, y_board + 9, "J3 socket, 4.3 mm", pt=7.2, cls="b")
    # foam
    p.raw('<rect x="34" y="%g" width="66" height="8.6" fill="url(#dots)" stroke="#000" stroke-width="0.3"/>' % (y_board + 3.2))
    p.raw('<rect x="49" y="%g" width="36" height="4.6" fill="#fff"/>' % (y_board + 5.2))
    p.text(67, y_board + 9, "foam tape fills the gap", pt=7.2, anchor="middle")
    # PMS body
    p.raw('<rect class="box heavy" x="26" y="%g" width="96" height="22" rx="1.5"/>' % (y_board + 11.8))
    p.text(74, y_board + 21, "PMS7003, label face up against the foam", pt=7.5, anchor="middle", cls="b")
    p.text(74, y_board + 26, "its 2x5 header plugs into J3", pt=7, anchor="middle")
    p.raw('<path class="arrow" d="M 32 %g L 14 %g"/>' % (y_board + 30, y_board + 30))
    p.text(4, y_board + 36.5, "vents towards the bottom edge (J1 end)", pt=7)
    # gap dimension
    gx = 145
    p.raw('<path class="lead" d="M %g %g L %g %g M %g %g L %g %g M %g %g L %g %g"/>' % (
        gx, y_board + 3.2, gx, y_board + 11.8, gx - 2, y_board + 3.2, gx + 2, y_board + 3.2,
        gx - 2, y_board + 11.8, gx + 2, y_board + 11.8))
    p.text(gx + 3, y_board + 9, "gap", pt=7)
    p.text(gx + 3, y_board + 12.5, "= measure", pt=7)
    # tie
    p.raw('<path class="wire braid" d="M 50 %g L 50 %g M 50 %g L 50 %g"/>' % (
        y_board - 3, y_board + 0, y_board + 33.8, y_board + 37))
    p.text(53, y_board + 37.2, "cable tie through TIE1/TIE2 (dashed)", pt=7)
    p.text(2, 4, "SIDE VIEW, not to scale", pt=8.5, cls="b")
    return svg((0, 0, W, H), 150, p.body())


# ---------------------------------------------------------------- crimps

def crimp():
    W, H = 170, 60
    p = Pen(1.0)

    def contact(x, y, wings, ins, strands_out=False, label=""):
        # mating box, lance, wire barrel, insulation barrel, wire
        p.raw('<rect class="box" x="%g" y="%g" width="16" height="6"/>' % (x, y))
        p.raw('<path class="lead" d="M %g %g L %g %g" stroke-width="0.4"/>' % (x + 5, y, x + 9, y - 2.5))
        p.raw('<rect class="%s" x="%g" y="%g" width="9" height="6"/>' % ("hand" if wings else "box", x + 18, y))
        p.raw('<rect class="%s" x="%g" y="%g" width="8" height="7"/>' % ("hand" if ins else "box", x + 29, y - 0.5))
        # conductor
        p.raw('<rect x="%g" y="%g" width="%g" height="2" fill="#fff" stroke="#000" stroke-width="0.3"/>' % (
            x + 16.5 if not strands_out else x + 16.5, y + 2, 12.5 if wings else 4))
        # insulated wire
        start = x + 29 if ins else x + 22
        p.raw('<rect x="%g" y="%g" width="%g" height="4" fill="#bdbdbd" stroke="#000" stroke-width="0.3"/>' % (
            start, y + 1, x + 52 - start))
        if strands_out:
            p.raw('<path class="lead" d="M %g %g l 2 -3 M %g %g l 3 -2.5 M %g %g l 2 3"/>' % (
                x + 22, y + 2, x + 24, y + 2, x + 23, y + 4))
        p.text(x, y + 12, label, pt=7.2, cls="b")

    contact(4, 10, True, True, label="GOOD")
    p.text(4, 26, "conductor wings on bare strands, a", pt=6.8)
    p.text(4, 29.5, "short brush showing; insulation", pt=6.8)
    p.text(4, 33, "wings on the insulation", pt=6.8)
    contact(62, 10, True, False, label="BAD: stripped too long")
    p.text(62, 26, "insulation wings close on bare", pt=6.8)
    p.text(62, 29.5, "wire: no strain relief, breaks", pt=6.8)
    contact(118, 10, False, True, strands_out=True, label="BAD: stripped too short")
    p.text(118, 26, "insulation under the conductor", pt=6.8)
    p.text(118, 29.5, "wings: no contact; strands loose", pt=6.8)
    p.text(4, 42, "Parts of a contact, left to right: mating end, lance (the springy tab that locks it in the housing),", pt=7)
    p.text(4, 46, "conductor wings (crimp on bare strands), insulation wings (grip the insulation). Hatched = the wings in this", pt=7)
    p.text(4, 50, "picture that are correctly closed on their part of the wire.", pt=7)
    p.text(4, 4, "CRIMP CHECK UNDER THE LOUPE", pt=8.5, cls="b")
    return svg((0, 0, W, H), 160, p.body())


# ---------------------------------------------------------------- cables

def _housing(p, x, y, n, title, sub, labels=None, pitch=7, vertical=True, right=False):
    """A connector drawn as a column of numbered cavities. Returns the wire end points."""
    h = n * pitch + 2
    p.raw('<rect class="box heavy" x="%g" y="%g" width="14" height="%g" rx="1"/>' % (x, y, h))
    p.text(x + 7, y - 6, title, pt=8, anchor="middle", cls="b")
    p.text(x + 7, y - 2.4, sub, pt=6.8, anchor="middle")
    ends = []
    for i in range(n):
        cy = y + 1 + pitch * i + pitch / 2
        p.raw('<rect class="box" x="%g" y="%g" width="6" height="%g"/>' % (x + 4, cy - pitch / 2 + 0.8, pitch - 1.6))
        p.text(x + 7, cy + 1.3, (labels or [str(k + 1) for k in range(n)])[i], pt=7.5, anchor="middle", cls="b m")
        ends.append((x + 14 if not right else x, cy))
    return ends


def _blank(p, x, y, w=20):
    p.raw('<rect class="box" x="%g" y="%g" width="%g" height="4.4" rx="0.4"/>' % (x, y - 3.4, w))


ENV = [(1, "VBAT"), (2, "GND"), (3, "SDA"), (4, "SCL"), (5, "AS3935_IRQ"), (6, "5V_AQI"), (7, "PMS_RX"), (8, "PMS_TX")]


def env_cable():
    W, H = 180, 104
    p = Pen(1.0)
    left = _housing(p, 6, 22, 8, "XH-8 housing", "into Board B J1", pitch=8)
    right = _housing(p, 156, 22, 8, "GX16-8 plug", "solder cups", pitch=8, right=True)
    for (n, net), (lx, ly), (rx, ry) in zip(ENV, left, right):
        p.raw('<path class="wire" d="M %g %g L %g %g"/>' % (lx, ly, rx, ry))
        p.text(24, ly - 1.1, "%d  %s" % (n, net), pt=7.5, cls="b")
        p.text(70, ly - 1.1, "colour:", pt=7)
        _blank(p, 81, ly - 0.9, 26)
        p.text(152, ly - 1.1, "cup %d" % n, pt=7, anchor="end")
    # braid
    yb = 22 + 8 * 8 + 9
    p.raw('<path class="wire braid" d="M 30 %g L 149 %g L 149 %g L 156 %g"/>' % (yb, yb, left[1][1] + 3.5, right[1][1] + 0.6))
    p.text(30, yb + 4.5, "braid (dashed): cut back and sleeved at the XH end, NOT connected there;", pt=7)
    p.text(30, yb + 8, "soldered into GX cup 2 with the GND core at the box end", pt=7)
    p.raw('<path class="lead" d="M 24 %g L 30 %g"/>' % (yb - 2, yb))
    p.text(24, yb - 3, "✕", pt=8, anchor="middle", cls="b")
    p.text(6, 4, "ENV CABLE: 8-core shielded, about 2 m. Pin n at one end = pin n at the other.", pt=8.5, cls="b")
    p.text(6, 8.2, "Write each core's colour in its box as you go, e.g. “red” for VBAT.", pt=7)
    return svg((0, 0, W, H), 172, p.body())


def pigtail():
    W, H = 180, 104
    p = Pen(1.0)
    cups = _housing(p, 6, 22, 8, "GX16-8 socket", "panel cups, in the box", pitch=8)
    xh5 = _housing(p, 132, 22, 5, "XH-5", "to Board A J4", pitch=7.4, right=True)
    xh4 = _housing(p, 132, 72, 4, "XH-4", "to Board A J5", pitch=7.4, right=True)
    nets5 = ["VBAT", "GND", "SDA", "SCL", "IRQ"]
    nets4 = ["5V_AQI", "GND", "UART_TX", "UART_RX"]
    for i in range(5):
        (cx, cy), (hx, hy) = cups[i], xh5[i]
        mid = 60 + i * 3
        p.raw('<path class="wire" d="M %g %g L %g %g L %g %g L %g %g"/>' % (cx, cy, mid, cy, mid, hy, hx, hy))
        p.text(hx + 15.5, hy + 1.2, "J4.%d %s" % (i + 1, nets5[i]), pt=6.8)
    for i, cup in enumerate((6, 2, 7, 8)):
        (cx, cy), (hx, hy) = cups[cup - 1], xh4[i]
        mid = 88 + i * 3
        cls = "wire" if cup != 2 else "wire braid"
        p.raw('<path class="%s" d="M %g %g L %g %g L %g %g L %g %g"/>' % (cls, cx, cy + (1.6 if cup == 2 else 0), mid,
                                                                          cy + (1.6 if cup == 2 else 0), mid, hy, hx, hy))
        p.text(hx + 15.5, hy + 1.2, "J5.%d %s" % (i + 1, nets4[i]), pt=6.8)
    for i, (n, net) in enumerate(ENV):
        p.text(23, cups[i][1] - 1.2, net, pt=6.8)
    p.text(34, cups[1][1] - 1.2, "← TWO wires in this cup", pt=6.8, cls="b")
    p.text(6, 4, "BOX PIGTAIL: single cores from the 8-core off-cut", pt=8.5, cls="b")
    p.text(6, 8.2, "Cup 2 (GND) feeds both housings; its second wire is drawn dashed.", pt=7)
    return svg((0, 0, W, H), 172, p.body())


def lightning():
    W, H = 180, 72
    p = Pen(1.0)
    ph5 = _housing(p, 6, 22, 5, "PH-5 housing", "into Board B J2", pitch=8)
    grav = _housing(p, 150, 22, 4, "Gravity PH-4", "on the SEN0290", pitch=8, right=True,
                    labels=["+", "−", "C", "D"])
    nets = ["VBAT", "GND", "SCL", "SDA", "AS3935_IRQ"]
    for i in range(4):
        (ax, ay), (bx, by) = ph5[i], grav[i]
        p.raw('<path class="wire" d="M %g %g L %g %g"/>' % (ax, ay, bx, by))
        p.text(24, ay - 1.1, "%d  %s" % (i + 1, nets[i]), pt=7.5, cls="b")
        p.text(72, ay - 1.1, "colour:", pt=7)
        _blank(p, 83, ay - 0.9, 24)
    ax, ay = ph5[4]
    p.raw('<path class="wire" d="M %g %g L 140 %g"/>' % (ax, ay, ay))
    p.raw('<rect class="box heavy" x="140" y="%g" width="20" height="7" rx="0.8"/>' % (ay - 3.5))
    p.text(150, ay + 1.2, "Dupont F", pt=7, anchor="middle", cls="b")
    p.text(162, ay + 1.2, "→ IRQ pin", pt=7)
    p.text(24, ay - 1.1, "5  AS3935_IRQ", pt=7.5, cls="b")
    p.text(72, ay - 1.1, "colour:", pt=7)
    _blank(p, 83, ay - 0.9, 24)
    p.text(6, 4, "LIGHTNING LEAD: J2 to the DFRobot module under the screen cap", pt=8.5, cls="b")
    p.text(6, 8.2, "Check + − C D against the module's own silk before crimping; it decides which cavity is which.", pt=7)
    return svg((0, 0, W, H), 172, p.body())


# ---------------------------------------------------------------- power-up flow

FLOW = [
    ("1", "Inspect and meter", "no shorts; SDA, SCL 10 k to VBAT", "Stage 1"),
    ("2", "Solder J3, J2, J1; meter again", "same readings as before", "Stage 2"),
    ("3", "Make and test the three cables", "pin n to pin n; no shorts; braid at box end only", "Stage 3"),
    ("4", "Board B alone: 3.30 V, 10 mA limit", "supply reads 0.000 A; single-digit µA", "Stage 4.1"),
    ("5", "Add the AS3935 module: 20 mA limit", "tens of µA; record it", "Stage 4.2"),
    ("6", "PMS7003 on J3, 5 V on J1.6, 200 mA limit", "fan runs; frames start 42 4D 00 1C", "Stage 4.3"),
    ("7", "Onto Board A over the full cable", "cell or 1 A+ supply; 5V_AQI 0 V when idle", "Stage 4.4"),
    ("8", "Sensor tests and I2C edges", "0x44, 0x76, 0x03; readings sane", "Stage 5"),
]


def power_flow():
    W, H = 180, 8 * 16 + 2
    p = Pen(1.0)
    x, w, h = 30, 92, 11
    for i, (n, what, ok, where) in enumerate(FLOW):
        y = 4 + i * 16
        p.raw('<rect class="box heavy" x="%g" y="%g" width="%g" height="%g" rx="1.2"/>' % (x, y, w, h))
        p.raw('<rect class="tick-box box" x="%g" y="%g" width="4.4" height="4.4"/>' % (x - 7, y + 3.3))
        p.text(x + 3, y + 4.6, "%s  %s" % (n, what), pt=8, cls="b")
        p.text(x + 3, y + 8.8, "pass: " + ok, pt=7)
        p.text(x + w + 2, y + 4.6, where, pt=7, cls="m")
        if i < len(FLOW) - 1:
            p.raw('<path class="arrow" d="M %g %g L %g %g"/>' % (x + w / 2, y + h, x + w / 2, y + 15.6))
        p.raw('<path class="arrow fail" d="M %g %g L %g %g"/>' % (x + w + 18, y + 7.5, x + w + 30, y + 7.5))
        p.text(x + w + 31, y + 8.6, "fail: stop, fix", pt=6.8)
    return svg((0, 0, W, H), 165, p.body())


FIGS = {
    "board-front": board_front,
    "board-back": board_back,
    "j3-map": j3_map,
    "pms-side": pms_side,
    "crimp": crimp,
    "env-cable": env_cable,
    "pigtail": pigtail,
    "lightning": lightning,
    "power-flow": power_flow,
}
