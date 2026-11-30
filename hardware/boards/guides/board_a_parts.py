"""Board A rev0: parts, solder passes and board drawings, shared by the solder sheet
(board_a_solder_sheet.py) and the bring-up guide's figures (board_a_bringup_figs.py).

Values, packages, LCSC numbers, sides and positions come from the EasyEDA exports in
hardware/cad/board-a/ (BOM + pick-and-place), read with the standard library. The
drawings use the gerbers JLC made the board from (gerber_svg.py), so pads, outline and
silkscreen are the real ones.

The design is proven (the first rev0 has run leaf to cloud since 2026-08-05), so the order
serves assembly, not design checks: the top side goes on with solder paste on a hot plate
too small for the whole board, so it is done as a left and a right zone split at SPLIT_X;
then the back-side caps and the through-hole parts by iron; the E220 last, by iron, once
its 5 V rail has measured right. Zone membership is computed from the pick-and-place, so
SMD_GROUPS only says the order and the notes.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CAD = os.path.join(REPO, "hardware", "cad", "board-a")
BOM_XLSX = os.path.join(CAD, "board-a-rev0-bom.xlsx")
PNP_XLSX = os.path.join(CAD, "board-a-rev0-pick-and-place.xlsx")
GERBERS = os.path.join(REPO, "hardware", "fab", "board-a", "board-a-rev0-gerber-2026-07-13.zip")

# The top-side SMD parts, in placement order within a zone: finest pitch first, tallest last.
# Each row is one part number; a row that spans both zones is split between them.
SMD_GROUPS = [
    ("Fine-pitch ICs", "Least paste of anything here. Place under the loupe, pin 1 to the silk dot.", [
        ("U3 U4", "TPS61023, SOT-563, 0.5 mm pitch: a thin line of paste across each pad row, no more. U3 makes 5V_RADIO, U4 5V_AQI."),
        ("U6", "CN3801, SSOP-10. Pin 1 to the silk dot."),
        ("U1", "ATtiny3226, SOIC-20. Pin 1 to the silk dot or notch."),
    ]),
    ("SOT-23 transistors", "", [
        ("Q1 Q2", "P-FET: AO3407, or a checked substitute (CJ2307, SI2307, IRLML9301; board-a-core.md). Go by the reel label, not the top marking. Q1 the solar reverse-polarity FET, Q2 the charger pass FET."),
        ("Q3", "N-FET (2N7002), charge inhibit. Same package as the P-FETs: don't mix them up."),
    ]),
    ("0805 resistors", "One value at a time: open one tape, place all of that value, close it.", [
        ("R8", "0.24 ohm charge-current sense. Looks like any 0805: keep it in its tape until it goes down."),
        ("R3 R5", "732 k, boost feedback top."),
        ("R4 R6 R12 R19", "100 k: boost feedback bottom (R4, R6), MPPT bottom (R12), Q3 gate pulldown (R19)."),
        ("R9", "390 k, MPPT top."),
        ("R10", "1 M, battery sense top."),
        ("R13", "330 k, battery sense bottom."),
        ("R14", "120 ohm, COM compensation."),
        ("R2", "10 k, UART_RX clamp."),
        ("R1 R7 R11 R15 R16 R17 R18", "1 k: STATUS LED, UART_TX, UPDI, the rain and wind filters, the charger LEDs."),
    ]),
    ("0805 capacitors", "", [
        ("C1 C6 C10 C13 C17 C18 C19 C20", "100 nF."),
        ("C16", "220 nF, COM compensation. Same size as the 100 nF: keep it in its tape."),
    ]),
    ("0805 LEDs", "Polarity: diode test, and the end that glows with the black lead on it is the cathode. Cathode on the lower pad, the cut-corner outline nearer the connectors.", [
        ("LED1 LED2 LED3", "Same red 0805. LED1 STATUS; LED2 DONE and LED3 CHRG for the charger. The green mark is not confirmed as the cathode for this part: test one per reel."),
    ]),
    ("1206 capacitors", "", [
        ("C2 C3 C7 C8", "22 uF boost outputs: C2, C3 on 5V_RADIO; C7, C8 on 5V_AQI."),
        ("C12 C15", "10 uF: charger input (C12) and VBAT (C15). C4 and C9 are the same part, on the back."),
    ]),
    ("SMA diodes", "Polarity: the band is the cathode. Match it to the silk on every one.", [
        ("D1 D2", "SS34: charger series block and freewheel."),
        ("D3", "SMAJ8.5A, solar input TVS."),
        ("D4 D5 D6", "SMAJ5.0A clamps: rain, anemometer, vane."),
    ]),
    ("Power inductors", "Two sizes. Don't swap them.", [
        ("L6 L7", "1 uH, 5 x 5 mm, boost inductors (L6 for U3, L7 for U4)."),
        ("L3", "33 uH, 6 x 6 mm, charger inductor."),
    ]),
    ("Electrolytic caps", "Polarity: the dark band on the can marks minus. Match the silk.", [
        ("C5 C11", "100 uF, 8 mm can: radio bulk (C5) and charger input (C11)."),
        ("C14", "10 uF, 4 mm can, on VBAT."),
    ]),
    ("Qwiic connector", "Optional.", [
        ("QWIIC", "SparkFun right-angle Qwiic (JST-SH), not in the LCSC order. Reflow it only if its plastic is rated for it; otherwise fit it by iron with the through-hole parts."),
    ]),
]

# The hot plate is too small for the whole board (115.8 x 44.7 mm), so the top side is
# reflowed in two zones split at this x (board mm, the pick-and-place frame). The line runs
# between U1 and R15/C17/D4: no top-side SMD part straddles it.
SPLIT_X = 76.2
THROUGH_HOLE = ["BATTERY", "CN4", "BOARD-B", "AQI/PMSx003", "RAIN", "WIND", "UPDI", "RST"]
TH_NOTES = {
    "BATTERY": "3.81 mm screw terminal. Label the battery and solar leads: a swap puts panel voltage (about 7.2 V open circuit) on VBAT.",
    "CN4": "SOLAR, XH-2.",
    "BOARD-B": "XH-5 to Board B: VBAT, GND, SDA, SCL, IRQ.",
    "AQI/PMSx003": "XH-4 to the PMS: 5V_AQI, GND, TX, RX.",
    "RAIN": "XH-3: rain, GND, GND.",
    "WIND": "XH-5: VBAT, GND, vane, anemometer, GND.",
    "UPDI": "XH-3: UPDI (through R11), GND, VBAT.",
    "RST": "Service button on PB4. Firmware gives it meaning; it is not a hardware reset.",
}


def _zone_steps(parts, left):
    """SMD_GROUPS restricted to one zone of the top side."""
    steps = []
    for title, hint, items in SMD_GROUPS:
        rows = []
        for des, note in items:
            for d in des.split():
                if d not in parts:
                    sys.exit("board A: %s is in SMD_GROUPS but not in the BOM" % d)
            ds = [d for d in des.split()
                  if parts[d]["side"] == "top" and (parts[d]["x"] < SPLIT_X) == left]
            if ds:
                rows.append((" ".join(ds), note))
        if rows:
            steps.append((title, hint, rows))
    return steps


def build_stages(parts):
    """The passes, in order. Same shape as before: title, guide section, what it is, steps, checks."""
    return [
        {"title": "Left zone, hot plate", "guide": "§1", "method": "paste",
         "adds": "Top-side SMD left of the split: charger, MCU, the AQI boost, LEDs.",
         "steps": _zone_steps(parts, True),
         "check": [("Loupe: U6, U1 and U4 have no bridges; every part flat and square", None),
                   ("Nothing tombstoned or skewed; all paste melted, none grey or grainy", None)]},
        {"title": "Right zone, hot plate", "guide": "§2", "method": "paste",
         "adds": "Top-side SMD right of the split: the radio boost, its bulk cap, the wind and rain filters.",
         "steps": _zone_steps(parts, False),
         "check": [("Loupe: U3 has no bridges; every part flat and square", None),
                   ("Left-zone parts by the split line didn't move when it remelted", None)]},
        {"title": "Back side and through-hole, iron", "guide": "§3", "method": "iron",
         "adds": "C4 and C9 on the back, then every connector and the button. Not the radio yet.",
         "steps": [("Back side", "Flip the board onto something soft so the top parts don't take the weight.",
                    [("C4 C9", "10 uF boost input caps, under U3 and U4.")]),
                   ("Connectors and button", "Solder one pin, check the part sits flat and square, then the rest.",
                    [(d, TH_NOTES[d]) for d in THROUGH_HOLE])],
         "check": [("No short: VBAT, solar +, 5V_RADIO, 5V_AQI, each to GND", None),
                   ("Solar + to VBAT: no low reading", None)]},
        {"title": "Radio, iron", "guide": "§5", "method": "iron",
         "adds": "The E220 goes on only after §4 has shown 5V_RADIO at 4.95 V.",
         "steps": [("E220 radio module", "Through-hole. Check which variant you are fitting (T22D or T30D).",
                    [("U2", "Seat it fully, solder two opposite corner pins, check it is flat, then the rest. Antenna on before any transmit.")])],
         "check": [("§4 passed: programmed, BODCFG 0x24, 5V_RADIO 4.95 V, charger runs", None),
                   ("Production firmware flashed with STATION_ID", "ID"),
                   ("Coordinator log: STATUS, then nvram_ok=1 on the second boot", None)]},
    ]


STAGES = None     # filled by stages(); kept as a name for the figure and sheet code


def stages(parts):
    global STAGES
    if STAGES is None:
        STAGES = build_stages(parts)
    return STAGES


def zone_extent(parts, left, pad=0.5):
    """x and y span (board mm) of one zone's top-side SMD parts, pads included roughly."""
    import math
    xs, ys = [], []
    for _, _, items in stages(parts)[0 if left else 1]["steps"]:
        for des, _ in items:
            for d in des.split():
                p = parts[d]
                L, W = body_size(p["fp"])
                r = math.radians(p["rot"])
                hx = abs(L / 2 * math.cos(r)) + abs(W / 2 * math.sin(r)) + pad
                hy = abs(L / 2 * math.sin(r)) + abs(W / 2 * math.cos(r)) + pad
                xs += [p["x"] - hx, p["x"] + hx]
                ys += [p["y"] - hy, p["y"] + hy]
    return min(xs), max(xs), min(ys), max(ys)


# On the BOM but normally not fitted by hand: listed, not ticked.
NOT_FITTED = [
    ("BT1", "On-board 18650 holder (back side). The battery is off-board on rev0 "
            "(holder + PCM strip on the BATTERY pigtail), so leave this empty unless you use the on-board holder."),
]

# one tint per pass (black labels stay readable on all of them, in colour or grey)
STAGE_TINT = ["#f6b0a0", "#a9d8f0", "#c3e3a0", "#d3bdf2"]


def stage_of(parts):
    """designator -> pass index (0-based)."""
    out = {}
    for i, st in enumerate(stages(parts)):
        for _, _, items in st["steps"]:
            for des, _ in items:
                for d in des.split():
                    out[d] = i
    return out


# --- reading the EasyEDA xlsx exports with the standard library --------------------------------
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    tag = "{%s}t" % NS["m"]
    shared = ["".join(t.text or "" for t in si.iter(tag))
              for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)]
    rows = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter("{%s}row" % NS["m"]):
        row = {}
        for c in r.findall("m:c", NS):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find("m:v", NS)
            if v is None:
                inline = c.find("m:is", NS)
                val = "".join(t.text or "" for t in inline.iter(tag)) if inline is not None else ""
            else:
                val = shared[int(v.text)] if c.get("t") == "s" else v.text
            row[col] = (val or "").strip()
        rows.append(row)
    cols = sorted(rows[0], key=lambda s: (len(s), s))
    keys = [rows[0][c] for c in cols]
    return [{k: r.get(c, "") for k, c in zip(keys, cols)} for r in rows[1:] if any(r.values())]


def short_package(fp):
    for pat, name in [(r"^C0805|^R0805|^LED0805", "0805"), (r"^C1206", "1206"),
                      (r"SOT-563", "SOT-563"), (r"SOT-23", "SOT-23"), (r"SSOP-10", "SSOP-10"),
                      (r"SOIC-20", "SOIC-20"), (r"^SMA_", "SMA"),
                      (r"CAP-SMD_BD8", "8 mm can"), (r"CAP-SMD_BD4", "4 mm can"),
                      (r"VLS6045", "6 x 6 mm"), (r"FNR50", "5 x 5 mm"),
                      (r"XH-(\d)A|XHB-(\d)A", None), (r"DB301V", "3.81 mm terminal"),
                      (r"TS-1093", "tact switch, TH"), (r"E220", "module, TH"),
                      (r"JST_SMD_1.0mm", "JST-SH RA, SMD"), (r"18650", "18650 holder, SMD")]:
        m = re.search(pat, fp)
        if m:
            return ("XH-%s, TH" % (m.group(1) or m.group(2))) if name is None else name
    return fp


def load_parts():
    """designator -> dict(value, package, mpn, lcsc, side, fp, and from the pick-and-place x, y, rot, pad1)."""
    mm = lambda v: float(v.replace("mm", ""))
    pnp = {r["Designator"]: r for r in read_xlsx(PNP_XLSX)}
    parts = {}
    for r in read_xlsx(BOM_XLSX):
        value = r["Value"] or r["Comment"]
        for d in r["Designator"].split(","):
            d = d.strip()
            q = pnp.get(d, {})
            parts[d] = {
                "value": value,
                "package": short_package(r["Footprint"]),
                # the MPN when it says something the value doesn't, else the maker (Latin name only)
                "mpn": (r["Manufacturer Part"] if r["Manufacturer Part"] not in ("", value)
                        else re.sub(r"\(.*?\)", "", r["Manufacturer"]).strip()),
                "lcsc": r["Supplier Part"],
                "side": {"T": "top", "B": "back"}.get(q.get("Layer", ""), "?"),
                "fp": r["Footprint"],
            }
            if q:
                parts[d].update(x=mm(q["Mid X"]), y=mm(q["Mid Y"]), rot=float(q["Rotation"] or 0),
                                pad1=(mm(q["Pad X"]), mm(q["Pad Y"])))
    return parts


def check_coverage(parts):
    """Every BOM part is in exactly one stage step or in NOT_FITTED; rows share one part."""
    placed = []
    for st in stages(parts):
        for _, _, items in st["steps"]:
            for des, _ in items:
                ds = des.split()
                for d in ds:
                    if d not in parts:
                        sys.exit("board A: %s is in STAGES but not in the BOM" % d)
                for d in ds[1:]:
                    a, b = parts[ds[0]], parts[d]
                    if (a["package"], a["lcsc"]) != (b["package"], b["lcsc"]):
                        sys.exit("board A: %s and %s share a row but differ in the BOM" % (ds[0], d))
                placed += ds
    skipped = {d for d, _ in NOT_FITTED}
    missing = sorted(set(parts) - set(placed) - skipped)
    dupes = sorted({d for d in placed if placed.count(d) > 1})
    if missing or dupes:
        sys.exit("board A: BOM parts in no stage: %s; in two: %s" % (missing, dupes))
    return placed


# --- drawing ---------------------------------------------------------------------------------------
FIXED_SIZE = [(r"^(C|R|LED)0805", (2.0, 1.25)), (r"^C1206", (3.2, 1.6)), (r"DB301V", (7.6, 7.2)),
              (r"TS-1093", (6.0, 3.6)), (r"E220", (21.0, 36.0)), (r"JST_SMD_1.0mm", (6.0, 4.3)),
              (r"18650", (20.7, 77.1))]   # this footprint draws its length along y


def body_size(fp):
    """Body (length along the rotation-0 x axis, width) in mm, read from the EasyEDA footprint name."""
    for pat, size in FIXED_SIZE:
        if re.search(pat, fp):
            return size
    m = re.search(r"XHB?-(\d)A", fp)
    if m:
        return ((int(m.group(1)) - 1) * 2.5 + 4.9, 5.75)
    m = re.search(r"L([\d.]+)-W([\d.]+)(?:-P[\d.]+)?(?:-LS([\d.]+))?", fp)
    if m:
        w = float(m.group(2))
        if re.match(r"SOIC|SSOP|SOT", fp):     # leads on the long sides: LS is the span across them
            w = max(w, float(m.group(3) or 0))
        return float(m.group(1)), w
    sys.exit("board A: no body size for footprint %s" % fp)


SVG_CSS = """<style>
.ba .outline { fill: #f7f8f4; stroke: #000; stroke-width: 0.3; }
.ba .pad { fill: #c9c9c9; stroke: #8a8a8a; stroke-width: 0.04; }
.ba .silk { fill: none; stroke: #b0b0b0; stroke-linecap: round; stroke-linejoin: round; }
.ba .silk.fill { fill: #b0b0b0; stroke: none; }
.ba .hole { fill: #fff; stroke: #666; stroke-width: 0.06; }
.ba .hole.slot-edge { fill: none; stroke: #666; stroke-linecap: round; }
.ba .hole.slot { fill: none; stroke: #fff; stroke-linecap: round; }
.ba .body { stroke: #111; stroke-width: 0.16; fill-opacity: 0.88; }
.ba .body.hi { stroke-width: 0.32; }
.ba .body.done { fill: #e4e4e4; stroke: #9a9a9a; stroke-width: 0.1; }
.ba .body.big { fill-opacity: 0.35; }
.ba .body.nf { fill: none; stroke-dasharray: 0.8 0.5; stroke-width: 0.2; }
.ba .p1 { fill: #000; }
.ba text { font-family: "IBM Plex Mono", Menlo, monospace; font-weight: 600; fill: #000;
  paint-order: stroke; stroke: #fff; stroke-linejoin: round; text-anchor: middle; dominant-baseline: central; }
.ba text.dim { fill: #8a8a8a; font-weight: 400; }
.ba text.ba-tag { font-family: "IBM Plex Mono", Menlo, monospace; stroke: none; fill: #fff; }
.ba .ba-tagbox { fill: #000; }
.ba .ba-split { fill: none; stroke: #000; }
.ba .ba-plate { fill: none; stroke: #000; }
.ba text.ba-zone { font-family: "IBM Plex Mono", Menlo, monospace; font-weight: 600; stroke: none; dominant-baseline: auto; }
.ba .ba-lead { fill: none; stroke: #000; }
.ba .dot { fill: #000; }
</style>"""

_board = None


def board():
    global _board
    if _board is None:
        sys.path.insert(0, HERE)
        from gerber_svg import Board
        _board = Board.from_zip(GERBERS)
    return _board


def draw(side, parts, style, width_mm, font_mm, tags=(), margin=(3.0, 3.0), split=False, plate=None):
    """The board from one side, with part bodies drawn from the pick-and-place.

    style(designator) -> None (don't draw), or (kind, fill) where kind is "hi" (bold, labelled),
    "on" (normal, labelled), "done" (grey, small grey label) or "nf" (dashed, not fitted).
    tags: [(designator, text, dx, dy)] probe callouts: a black label offset (dx, dy) drawing mm
    from the part's centre (y down), with a leader back to the part.
    margin: (top, bottom) in board mm around the outline.
    split: draw the hot-plate zone line at SPLIT_X. plate: (x0, x1, y0, y1) board mm, drawn as a
    dashed frame labelled "on the plate".
    """
    b = board()
    side_pad = 3.0
    top, bottom = margin
    vw, vh = b.w + 2 * side_pad, b.h + top + bottom
    k = width_mm / vw                         # paper mm per board mm
    fs = font_mm / k
    out = ['<svg xmlns="http://www.w3.org/2000/svg" class="ba" width="%.1fmm" height="%.1fmm" viewBox="%.2f %.2f %.2f %.2f">'
           % (width_mm, vh * k, -side_pad, -top, vw, vh), SVG_CSS, b.svg(side)]
    labels = []
    area = lambda d: body_size(parts[d]["fp"])[0] * body_size(parts[d]["fp"])[1]
    for d in sorted(parts, key=lambda d: -area(d)):
        p = parts[d]
        if "x" not in p or p["side"] != side:
            continue
        st = style(d)
        if st is None:
            continue
        kind, fill = st
        L, W = body_size(p["fp"])
        cx, cy = b.tx(p["x"], p["y"], side)
        rot = -p["rot"] if side == "top" else p["rot"]
        big = L * W > 300
        cls = {"hi": "body hi", "on": "body", "done": "body done", "nf": "body nf"}[kind] + (" big" if big else "")
        out.append('<rect class="%s" x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="0.2" fill="%s" '
                   'transform="translate(%.2f %.2f) rotate(%g)"/>'
                   % (cls, -L / 2, -W / 2, L, W, fill or "none", cx, cy, rot))
        if kind in ("hi", "on") and d[0] in "UQ" and d != "U2":
            px, py = b.tx(p["pad1"][0], p["pad1"][1], side)
            out.append('<circle class="p1" cx="%.2f" cy="%.2f" r="0.32"/>' % (px, py))
        size = fs * (1.25 if big or L * W > 20 else 1.0) * (0.8 if kind == "done" else 1.0)
        label = d + (" (not fitted)" if kind == "nf" else "")
        tall = (round(p["rot"]) % 180 == 90) and L > 1.3 * W     # upright parts, upright labels
        labels.append('<text%s x="%.2f" y="%.2f" font-size="%.2f" stroke-width="%.2f"%s>%s</text>'
                      % (' class="dim"' if kind == "done" else "", cx, cy, size, size * 0.28,
                         ' transform="rotate(-90 %.2f %.2f)"' % (cx, cy) if tall else "", label))
    for d, text, dx, dy in tags:
        p = parts[d]
        cx, cy = b.tx(p["x"], p["y"], side)
        tx, ty = cx + dx, cy + dy
        h = fs * 1.5
        w = len(text) * fs * 0.62 + fs * 0.9
        out.append('<path class="ba-lead" d="M %.2f %.2f L %.2f %.2f" stroke-width="%.2f"/>' % (cx, cy, tx, ty, fs * 0.1))
        out.append('<circle class="dot" cx="%.2f" cy="%.2f" r="%.2f"/>' % (cx, cy, fs * 0.25))
        out.append('<rect class="ba-tagbox" x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f"/>'
                   % (tx - w / 2, ty - h / 2, w, h, h * 0.25))
        out.append('<text class="ba-tag" x="%.2f" y="%.2f" font-size="%.2f">%s</text>' % (tx, ty, fs * 0.95, text))
    if split:
        sx, _ = b.tx(SPLIT_X, 0, side)
        out.append('<path class="ba-split" d="M %.2f %.2f L %.2f %.2f" stroke-width="%.2f" stroke-dasharray="%.2f %.2f"/>'
                   % (sx, -top + 0.4, sx, b.h + bottom - 0.4, fs * 0.16, fs * 0.6, fs * 0.4))
        for txt, dx, anchor in (("LEFT ZONE", -fs * 0.5, "end"), ("RIGHT ZONE", fs * 0.5, "start")):
            out.append('<text class="ba-zone" x="%.2f" y="%.2f" font-size="%.2f" style="text-anchor:%s">%s</text>'
                       % (sx + dx, -top + fs * 1.1, fs * 0.95, anchor, txt))
    if plate:
        x0, x1, y0, y1 = plate
        ax, ay = b.tx(x0, y1, side)
        bx, by = b.tx(x1, y0, side)
        out.append('<rect class="ba-plate" x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="1" stroke-width="%.2f" '
                   'stroke-dasharray="%.2f %.2f"/>' % (min(ax, bx), ay, abs(bx - ax), by - ay, fs * 0.22, fs * 0.9, fs * 0.5))
        out.append('<text class="ba-zone" x="%.2f" y="%.2f" font-size="%.2f" style="text-anchor:start">ON THE PLATE</text>'
                   % (min(ax, bx) + fs * 0.4, by + fs * 1.15, fs * 0.95))
    out += labels
    out.append("</svg>")
    return "\n".join(out)
