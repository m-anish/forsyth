"""board_views.py — top and back views of the coordinator carrier, one per soldering stage.

Positions come from the EasyEDA PCB's part list (project forsyth-coordinator, read 2026-11-22,
mils converted to mm, origin at the board's bottom-left, y up). Module bodies come from
coordinator-board.md §7. Outlines are part bodies, not copper. Parts in the stage being drawn
are bold and hatched; everything else is a light outline, so the view reads in black and white.
"""
from svgkit import INK, line, svg, text

S = 5.0              # svg units per mm
OX, OY = 150, 44     # board's top-left corner in the svg; callout labels go in the side margins
W, H = 800, 44 + 100 * S + 64

# designator: (x mm, y mm, rotation, footprint kind). From the PCB, mil / 39.37.
P = {
    "C1": (47.0, 61.5, 90, "can"), "C2": (84.6, 24.1, 90, "0805"), "C3": (80.0, 56.0, 0, "0603"),
    "C4": (83.5, 56.0, 0, "0805"), "C5": (87.0, 56.0, 0, "0603"), "C6": (25.4, 72.1, 0, "0603"),
    "C7": (50.0, 7.0, 0, "0805"), "C8": (37.5, 12.0, 90, "0805"), "C10": (44.5, 46.5, 0, "0603"),
    "C12": (30.0, 13.0, 0, "0805"), "C16": (68.6, 22.9, 180, "can"), "C17": (74.9, 32.8, 0, "0805"),
    "C18": (54.0, 39.5, 0, "0603"), "C19": (54.0, 42.5, 0, "0603"), "C20": (7.6, 87.6, 90, "0805"),
    "C21": (19.8, 87.6, 90, "0805"), "C22": (26.4, 91.4, 90, "0603"), "C23": (22.9, 92.5, 0, "0603"),
    "D1": (89.0, 21.0, 90, "sma"), "D2": (59.7, 4.8, 0, "sma"), "D3": (88.9, 26.7, 0, "sot6"),
    "F1": (89.0, 14.0, 90, "1812"),
    "Q1": (59.7, 8.4, 0, "sot"), "Q2": (14.0, 14.0, 0, "sot"), "Q3": (19.0, 14.0, 0, "sot"),
    "Q5": (74.9, 88.0, 0, "sot"), "Q6": (74.9, 84.0, 0, "sot"), "Q7": (48.8, 29.0, 0, "sot"),
    "Q8": (46.5, 35.1, 0, "sot"), "Q9": (59.0, 36.0, 0, "sot"), "Q10": (59.0, 44.0, 0, "sot"),
    "Q11": (59.0, 49.0, 0, "sot"),
    "R1": (92.6, 14.5, 90, "0603"), "R2": (92.6, 25.5, 90, "0603"),
    "R3": (7.6, 72.1, 0, "0603"), "R4": (11.2, 72.1, 0, "0603"), "R5": (14.7, 72.1, 0, "0603"),
    "R6": (18.3, 72.1, 0, "0603"), "R7": (21.8, 72.1, 0, "0603"), "R10": (14.0, 10.0, 0, "0603"),
    "R11": (19.0, 10.0, 0, "0603"), "R12": (90.0, 77.0, 0, "0603"), "R13": (74.9, 72.4, 0, "0603"),
    "R19": (74.9, 80.0, 0, "0603"), "R20": (74.9, 76.2, 0, "0603"), "R21": (46.5, 38.6, 0, "0603"),
    "R22": (46.5, 41.7, 0, "0603"), "R23": (54.0, 45.5, 0, "0603"), "R24": (54.0, 48.5, 0, "0603"),
    "R25": (59.0, 40.0, 0, "0603"), "R26": (63.5, 36.0, 0, "0603"), "R27": (63.5, 39.5, 0, "0603"),
    "R28": (63.5, 43.0, 0, "0603"), "R29": (63.5, 46.5, 0, "0603"), "R30": (22.9, 90.4, 0, "0603"),
    "R31": (49.8, 71.1, 90, "0603"),
    "U5": (30.0, 7.0, 0, "sot223"), "U16": (14.0, 87.6, 0, "sot223"), "U10": (54.0, 36.0, 0, "sot"),
    "SW1": (11.4, 96.3, 0, "sw"), "SW2": (43.2, 70.9, 0, "sw"),
    "U2": (96.2, 20.0, 90, "usbc"), "U3": (84.0, 5.0, 0, "kf301"), "U9": (70.0, 5.0, 0, "kf128"),
    "U1": (67.0, 63.5, 0, "jstsh"), "H9": (56.0, 63.5, 0, "hdr4"), "H10": (88.9, 62.5, 0, "hdr6"),
    "H14": (4.8, 77.5, 90, "hdr3"),
    # female strips the modules plug into (named by the module)
    "U18 strip": (41.5, 48.5, 90, "hdr7"), "H11": (68.8, 38.65, 90, "hdr6"),
    "U6 strip a": (87.45, 51.2, 0, "hdr6"), "U6 strip b": (87.45, 30.8, 0, "hdr6"),
    "U8 strip": (38.8, 25.15, 90, "hdr4"), "U4 pins": (44.8, 14.05, 90, "hdr4"),
}
NOLABEL = {"U6 strip a", "U6 strip b", "U8 strip", "U4 pins", "U18 strip"}
SIZE = {  # body w × h in mm at rotation 0
    "0603": (1.6, 0.8), "0805": (2.0, 1.25), "1812": (4.5, 3.2), "sma": (4.3, 2.6), "sot": (2.9, 1.6),
    "sot6": (2.9, 1.6), "sot223": (6.5, 3.5), "can": (6.6, 6.6), "sw": (5.1, 5.1), "usbc": (8.9, 7.3),
    "kf301": (10.0, 7.2), "kf128": (7.6, 7.0), "jstsh": (6.0, 4.2), "hdr4": (10.2, 2.5), "hdr6": (15.2, 2.5),
    "hdr3": (7.6, 2.5), "hdr7": (17.8, 2.5),
}
# modules and large bodies: (x0, y0, x1, y1) in mm, top side unless noted
MOD = {
    "U13": (29.1, 74.3, 47.1, 100.0), "U18": (0.0, 36.5, 43.0, 60.5), "H11": (47.3, 30.8, 70.3, 56.8),
    "U6": (75.0, 29.6, 102.0, 52.4), "U8": (2.0, 14.7, 40.0, 36.1), "U12": (50.2, 74.9, 69.2, 92.7),
    "U4": (43.0, 8.0, 55.0, 20.0),
}
BACK = {"BT1": (12.5, 58.0, 89.5, 98.0), "U7": (48.3, 0.3, 65.4, 26.5)}
HOLES = [(3.5, 3.5, 3.2), (96.5, 3.5, 3.2), (3.5, 96.5, 3.2), (96.5, 96.5, 3.2), (48.8, 32.3, 2.2),
         (48.8, 45.8, 2.2), (97.6, 50.9, 2.2), (10.2, 34.1, 1.8), (10.2, 15.7, 1.8), (36.5, 15.7, 1.8)]

LIGHT = "#b5b5b5"


def X(x, back=False):
    return OX + ((100 - x) if back else x) * S


def Y(y):
    return OY + (100 - y) * S


def rect_mm(x0, y0, x1, y1, back=False, fill="none", stroke=LIGHT, sw=1.0, dash=None, rx=0):
    xa, xb = sorted((X(x0, back), X(x1, back)))
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
            % (xa, Y(y1), xb - xa, Y(y0) - Y(y1), rx, fill, stroke, sw, d))


def part_box(x, y, rot, kind, hi, back=False):
    w, h = SIZE[kind]
    if rot % 180 == 90:
        w, h = h, w
    return rect_mm(x - w / 2, y - h / 2, x + w / 2, y + h / 2, back,
                   fill="url(#hatch)" if hi else "#fff", stroke=INK if hi else LIGHT, sw=1.4 if hi else 0.8, rx=1)


def base(back=False):
    """Board outline, holes, edge labels and an orientation key, the same in every view."""
    b = [rect_mm(0, 0, 100, 100, back, fill="#fff", stroke=INK, sw=2.2, rx=3)]
    for (x, y, d) in HOLES:
        b.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="%s" stroke-width="1.1"/>'
                 % (X(x, back), Y(y), d / 2 * S, INK))
    # the ESP32 antenna keepout, the one place copper must not be
    b.append(rect_mm(27.1, 93.5, 49.1, 100, back, fill="url(#cross)", stroke=INK, sw=0.8, dash="3 2"))
    b.append(text((X(27.1, back) + X(49.1, back)) / 2, OY - 8, "top edge: ESP32 antenna", 10.5, "middle", "bold"))
    usb_side = "left" if back else "right"
    b.append(text(OX + 50 * S, OY + 100 * S + 15, "bottom edge: power terminals and the TP4056 USB-C", 9.5,
                  "middle", "bold"))
    title = "BACK (board turned over left to right)" if back else "TOP side"
    b.append(text(OX, OY - 24, title, 13, weight="bold"))
    b.append(text(OX + 100 * S, OY - 24, "USB-C on the %s" % usb_side, 10.5, "end"))
    return b


def module(name, label, hi, back=False, dash=None, extra=""):
    x0, y0, x1, y1 = (BACK if name in BACK else MOD)[name]
    b = [rect_mm(x0, y0, x1, y1, back, fill="url(#hatch2)" if hi else "none", stroke=INK if hi else LIGHT,
                 sw=1.8 if hi else 0.9, dash=dash, rx=2)]
    cx, cy = (X(x0, back) + X(x1, back)) / 2, Y(y1) + 14
    b.append(text(cx, cy, label + (("\n" + extra) if extra else ""), 11 if hi else 9.5, "middle",
                  "bold" if hi else "normal", fill=INK if hi else "#888", halo=True))
    return b


def label_part(d, hi, back=False, dx=0, dy=0, anchor="middle"):
    x, y, rot, kind = P[d]
    w, h = SIZE[kind]
    if rot % 180 == 90:
        w, h = h, w
    if not hi or d in NOLABEL:
        return ""
    return text(X(x, back) + dx, Y(y) - h / 2 * S - 3 + dy, d, 9.5, anchor, "bold", halo=True)


def view(highlight, mods=(), back=False, notes=(), callouts=(), label_offsets=None):
    """highlight: designators to draw bold. mods: (name, label, extra) modules to draw bold.
    notes: (x, y, text) in svg units. callouts: (x_mm, y_mm, lx, ly, text) leader lines."""
    label_offsets = label_offsets or {}
    b = base(back)
    hi_mods = {m[0] for m in mods}
    if not back:
        for name, lab in (("U13", "U13 ESP32-S3"), ("U18", "U18 E220 (T30D outline)"), ("H11", "EG800AK on H11"),
                          ("U6", "U6 W5500"), ("U8", "U8 DS3231"), ("U12", "U12 Core1262 (later)"),
                          ("U4", "U4 boost")):
            if name not in hi_mods:
                b += module(name, lab, False, dash="4 3" if name in ("U12", "U4") else None)
        for d, (x, y, rot, kind) in P.items():
            if d not in highlight:
                b.append(part_box(x, y, rot, kind, False))
        for m in mods:
            b += module(m[0], m[1], True, dash="5 3" if m[0] in ("U12", "U4") else None,
                        extra=m[2] if len(m) > 2 else "")
        for d in highlight:
            if d in P:
                x, y, rot, kind = P[d]
                b.append(part_box(x, y, rot, kind, True))
        for d in highlight:
            if d in P:
                dx, dy, anc = label_offsets.get(d, (0, 0, "middle"))
                b.append(label_part(d, True, dx=dx, dy=dy, anchor=anc))
        # the back-side bodies show through as dotted ghosts, so you know what is underneath
        for name in BACK:
            x0, y0, x1, y1 = BACK[name]
            b.append(rect_mm(x0, y0, x1, y1, False, stroke="#999", sw=0.8, dash="1.5 2.5"))
    else:
        for name, lab in (("BT1", "BT1"), ("U7", "U7 TP4056")):
            if name not in hi_mods:
                b += module(name, lab, False, back=True)
        for m in mods:
            b += module(m[0], m[1], True, back=True, extra=m[2] if len(m) > 2 else "")
    for (px, py, side, ly, s) in callouts:
        sx, sy = X(px, back), Y(py)
        if side == "L":
            lx, anchor = OX - 12, "end"
        elif side == "R":
            lx, anchor = OX + 100 * S + 12, "start"
        else:                       # "B": below the board, ly is the label's x
            lx, ly, anchor = ly, OY + 100 * S + 36, "middle"
        b.append(line([(sx, sy), (lx, ly if side != "B" else ly - 12)], sw=1.0))
        b.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (sx, sy, INK))
        tx = lx + {"end": -3, "start": 3, "middle": 0}[anchor]
        b.append(text(tx, ly + 4, s, 10, anchor, "bold", halo=True))
    for (x, y, s) in notes:
        b.append(text(x, y, s, 10, halo=True))
    return svg(W, H, "".join(b))


def bt1_back():
    """The holder from the back: + pads at the far end from the USB-C, − pads at the USB-C end."""
    b = base(back=True)
    b += module("U7", "U7 TP4056", False, back=True)
    x0, y0, x1, y1 = BACK["BT1"]
    b.append(rect_mm(x0, y0, x1, y1, True, fill="#fff", stroke=INK, sw=1.8, rx=3))
    for cy in (68.5, 87.6):   # the two cell bays
        b.append(rect_mm(15.5, cy - 8.6, 86.5, cy + 8.6, True, fill="url(#hatch2)", stroke=INK, sw=1.0, rx=8))
        b.append(text(X(51, True), Y(cy) + 4, "18650 cell", 11, "middle", "bold", halo=True))
    for (x, sign) in ((10.1, "+"), (91.9, "−")):
        for cy in (68.5, 87.6):
            b.append(rect_mm(x - 2.65, cy - 3.7, x + 2.65, cy + 3.7, True, fill="#fff", stroke=INK, sw=1.6))
            b.append(text(X(x, True), Y(cy) + 8, sign, 26, "middle", "bold"))
    b.append(text(X(10.1, True) - 4, Y(57) + 4, "both + (VBAT):\nfar end from USB-C", 10.5, "end", "bold"))
    b.append(text(X(91.9, True) + 4, Y(57) + 4, "both − (BAT_CELL_N):\nthe USB-C end", 10.5, "start", "bold"))
    b.append(text(OX + 50 * S, Y(50), "Both cells face the same way. Check the holder's own moulding agrees,\n"
                  "and that the − pads do NOT beep to GND (U7's protection sits between).", 10.5, "middle"))
    return svg(W, H, "".join(b))


def all_views():
    v = {}
    foot = OY + 100 * S + 56
    v["board-stage-a.svg"] = view(
        ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R10", "R11", "R12", "R13", "R19", "R20", "R21", "R22", "R25",
         "R26", "R27", "R28", "R29", "R30", "R31", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C10", "C12", "C17",
         "C18", "C19", "C20", "C21", "C22", "C23", "F1", "D1", "D2", "Q1", "U5", "U16", "U2", "U3", "U9", "U4 pins"],
        mods=[("U4", "U4", "")],
        callouts=[(96.2, 20.0, "R", 444, "U2 USB-C: solder first"), (89.0, 21.0, "R", 405, "D1: band per silk"),
                  (89.0, 14.0, "R", 472, "F1 PTC"), (84.0, 5.0, "R", 520, "U3 '5V IN'"),
                  (70.0, 5.0, "B", 590, "U9 'EXT 1S CELL'"), (59.7, 4.8, "B", 450, "D2: band per silk"),
                  (49.0, 12.0, "B", 300, "U4 boost: check its pinout first"),
                  (30.0, 7.0, "L", 509, "U5 → 3V3P"), (14.0, 87.6, "L", 106, "U16 → 3V3_ESP"),
                  (14.7, 72.1, "L", 183, "R3–R7 sense dividers"), (74.9, 76.2, "R", 163, "R20 holds GPIO45 low")],
        notes=[(OX, foot, "Hatched = fit now. Dotted outlines = U7 and BT1, on the back.")])
    v["board-stage-a-back.svg"] = view([], mods=[("U7", "U7 TP4056", "on the back")], back=True,
                                       callouts=[(56.85, 1.0, "R", 520, "U7's USB-C")],
                                       notes=[(OX, foot, "U7 sits flat on six pads. Dry-fit and beep B− to U9 − "
                                                         "before heat.")])
    v["board-stage-b.svg"] = view(
        ["D3", "SW1", "SW2", "H14"],
        mods=[("U13", "U13 ESP32-S3", "antenna up")],
        callouts=[(29.6, 92.5, "L", 82, "pin 1 (GND), top-left"), (38.1, 97.0, "R", 56, "antenna over the keepout"),
                  (38.1, 84.0, "R", 124, "centre ground pad: hot air"), (11.4, 96.3, "L", 58, "SW1 RESET"),
                  (43.2, 70.9, "R", 189, "SW2 BOOT"), (4.8, 77.5, "L", 156, "H14 UART0: GND TX RX"),
                  (88.9, 26.7, "R", 410, "D3: pin-1 dot per silk")],
        notes=[(OX, foot, "Fit U13 before the battery holder: the back must be open for preheat.")])
    v["board-stage-c.svg"] = view(
        ["Q2", "Q3", "C1", "U18 strip"],
        mods=[("U18", "U18 E220", "body runs left of the strip")],
        callouts=[(41.5, 40.9, "B", 330, "pin 1 = M0, bottom of the row"),
                  (41.5, 56.1, "R", 262, "pin 7 = GND, top of the row"),
                  (0.5, 48.5, "L", 302, "SMA antenna off this edge"),
                  (47.0, 61.5, "R", 236, "C1 220 µF: + at the bottom"),
                  (16.5, 14.0, "L", 474, "Q2, Q3: E220 power switch")],
        notes=[(OX, foot, "Row, bottom to top: M0, M1, RXD, TXD, AUX, VCC, GND (the module's own names).")])
    v["board-stage-d.svg"] = view(
        ["Q7", "Q8", "Q9", "Q10", "Q11", "U10", "C16", "R23", "R24", "H11"],
        mods=[("H11", "EG800AK", "")],
        callouts=[(68.8, 45.0, "R", 318, "H11 pin 1 = RST (NC), top"),
                  (68.8, 32.3, "R", 382, "H11 pin 6 = VBAT, bottom"),
                  (48.8, 32.3, "B", 300, "MH5: M2 standoff"), (48.8, 45.8, "L", 315, "MH6: M2 standoff"),
                  (54.0, 47.0, "B", 470, "R23 or R24: one only, after §6.2"),
                  (68.6, 22.9, "R", 430, "C16 220 µF: + per silk"), (48.8, 29.0, "L", 400, "Q7 LTE supply switch")],
        notes=[(OX, foot, "H11, top to bottom: RST (not connected), PWRKEY, RX, TX, GND, VBAT. "
                          "The u.FL is on the module.")])
    v["board-stage-e.svg"] = view(
        ["H9", "H10", "U1", "U6 strip a", "U6 strip b", "U8 strip"],
        mods=[("U6", "U6 W5500", ""), ("U8", "U8 DS3231", "only the 4-pin row")],
        callouts=[(38.8, 29.0, "L", 400, "U8 row: GND at the top"), (38.8, 21.3, "L", 440, "U8 row: SCL at the bottom"),
                  (100.0, 41.0, "R", 339, "RJ45 overhangs the edge"),
                  (93.8, 51.2, "R", 296, "W5500 pin 1 (GND): beep it"),
                  (56.0, 63.5, "L", 226, "H9 OLED: GND VCC SCL SDA"), (88.9, 62.5, "R", 231, "H10 spare GPIO"),
                  (67.0, 63.5, "R", 208, "U1 Qwiic")],
        notes=[(OX, foot, "U8's row order is the mirror of the sheet's §1: find the orientation in §2 first.")])
    v["board-stage-f-back.svg"] = bt1_back()
    return v
