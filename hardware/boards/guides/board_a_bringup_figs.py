"""Figures for board-a-bringup.md: the real board (gerbers) with part bodies from the
pick-and-place. The pass being fitted is tinted and outlined in bold; earlier passes are
grey; later passes aren't drawn. The dashed line is the hot-plate zone split, a dashed frame
the area that must sit on the plate, and black labels mark where to probe.
Everything carries its meaning in words and line weight, so it prints in black and white.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_a_parts as A  # noqa: E402

W = 180          # figure width on the page, mm
FONT = 2.0       # label size on paper, mm

_parts = None


def parts():
    global _parts
    if _parts is None:
        _parts = A.load_parts()
        A.check_coverage(_parts)
    return _parts


def pass_style(i, done_upto=None):
    stage = A.stage_of(parts())
    done_upto = i if done_upto is None else done_upto

    def style(d):
        s = stage.get(d)
        if s is None:
            return None
        if s == i:
            return ("hi", A.STAGE_TINT[i])
        if s < done_upto:
            return ("done", None)
        return None
    return style


def plate(left):
    x0, x1, _, _ = A.zone_extent(parts(), left)
    b = A.board()
    return (x0 - 4, x1 + 4, b.y0 - 1.5, b.y1 + 1.5)


def zone(left):
    i = 0 if left else 1
    return lambda: A.draw("top", parts(), pass_style(i), W, FONT, split=True, plate=plate(left), margin=(6.0, 5.0))


def iron_top():
    return A.draw("top", parts(), pass_style(2), W, FONT, split=False)


def iron_back():
    return A.draw("back", parts(), pass_style(2), 120, FONT)


def radio():
    return A.draw("top", parts(), pass_style(3), W, FONT)


# probe labels for power-up: (designator, text, dx, dy) in drawing mm, y down
PROBES = [("C11", "VIN", -8.0, 0.0), ("C14", "VBAT", 0.0, 5.0), ("R8", "ICHG", 0.0, -4.6),
          ("C20", "VSENSE", 0.0, -7.0), ("C5", "5V_RADIO", 0.0, -7.0), ("C7", "5V_AQI", 0.0, -5.6)]


def probes():
    stage = A.stage_of(parts())

    def style(d):
        s = stage.get(d)
        return ("done", None) if s is not None and s < 3 else None
    return A.draw("top", parts(), style, W, FONT, tags=PROBES)


def board_map():
    stage = A.stage_of(parts())
    nf = {d for d, _ in A.NOT_FITTED}

    def style(d):
        if d in nf:
            return None
        return ("on", A.STAGE_TINT[stage[d]]) if d in stage else None
    return A.draw("top", parts(), style, W, FONT, split=True, margin=(6.0, 3.0))


def legend():
    short = ["1 Left zone, plate", "2 Right zone, plate", "3 Back and through-hole, iron", "4 Radio, iron"]
    xs = [0, 40, 82, 140]
    sw = "".join('<rect x="%d" y="0" width="7" height="4.5" fill="%s" stroke="#222" stroke-width="0.25"/>'
                 '<text x="%d" y="3.6" font-size="3.4" font-family="IBM Plex Sans, Helvetica, sans-serif">%s</text>'
                 % (xs[i], A.STAGE_TINT[i], xs[i] + 8.5, short[i]) for i in range(4))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="5mm" viewBox="0 0 180 5">%s</svg>' % sw


FIGS = {
    "board-map": board_map,
    "pass-legend": legend,
    "zone-left": zone(True),
    "zone-right": zone(False),
    "iron-top": iron_top,
    "iron-back": iron_back,
    "probes": probes,
    "radio": radio,
}
