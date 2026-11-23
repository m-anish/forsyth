#!/usr/bin/env python3
"""coordinator_figs.py — the figures for coordinator-bringup.md, as SVG.

    python3 hardware/boards/guides/coordinator_figs.py

writes hardware/boards/guides/figs/coordinator/*.svg. Board positions are in mm from the board's
bottom-left corner, y up, as in coordinator-board.md §7 and the EasyEDA PCB (project
forsyth-coordinator, read 2026-11-22). Re-run after a layout change and check the callouts.
"""
import os

from svgkit import INK, box, chip, dot, line, svg, text, write

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figs", "coordinator")


# ------------------------------------------------------------------ power tree ---
def rails():
    W, H = 820, 660
    b = []
    # row 1: input, fuse, VBUS, charger, VBAT, cells
    b.append(box(10, 65, 120, 50, "5 V in", "U2 USB-C · U3 '5V IN'"))
    b.append(line([(130, 90), (150, 90)]))
    b.append(box(150, 70, 60, 40, "F1", "PTC 2 A"))
    b.append(line([(210, 90), (300, 90)]))
    b.append(dot(228, 90)); b.append(line([(228, 90), (228, 125)], sw=1.4))
    b.append(box(198, 125, 60, 32, "D1", "TVS to GND", size=11, subsize=9.5))
    b.append(text(232, 82, "VBUS", 11.5, weight="bold")); b.append(text(262, 108, "probe: D1's band", 9.5, style="italic"))
    b.append(box(300, 65, 130, 50, "U7 TP4056 module", "charger + DW01A protection\n(on the back)", size=11.5,
                 subsize=9.5))
    b.append(line([(430, 90), (730, 90)]))
    b.append(text(440, 82, "VBAT", 11.5, weight="bold")); b.append(text(506, 108, "probe: U9 +", 9.5, style="italic"))
    b.append(dot(645, 90)); b.append(line([(645, 90), (645, 56)]))
    b.append(box(560, 8, 170, 48, "BT1 2 × 18650", "in parallel, + U9 'EXT 1S CELL'", size=11.5, subsize=9.5))
    b.append(text(300, 135, "cells' − reach GND only through U7's\nprotection FETs (BAT_CELL_N)", 9.5, style="italic"))
    # row 2: load sharing
    b.append(dot(280, 90)); b.append(line([(280, 90), (280, 180)]))
    b.append(box(240, 180, 80, 40, "D2 SS34", "on mains", size=11, subsize=9.5))
    b.append(dot(500, 90)); b.append(line([(500, 90), (500, 180)]))
    b.append(box(445, 180, 110, 40, "Q1 AO3401A", "on when no VBUS", size=11, subsize=9.5))
    b.append(line([(280, 220), (280, 270), (500, 270), (500, 220)]))
    b.append(text(300, 262, "SYS  3.0–4.8 V", 11.5, weight="bold")); b.append(text(300, 288, "probe: D2's band", 9.5, style="italic"))
    # row 3: boost
    b.append(dot(390, 270)); b.append(line([(390, 270), (390, 295)]))
    b.append(box(330, 295, 120, 44, "U4 TPS61023", "5 V boost module", size=11.5, subsize=9.5))
    b.append(line([(390, 339), (390, 375)]))
    b.append(line([(110, 375), (470, 375)]))
    b.append(text(398, 366, "5V", 11.5, weight="bold")); b.append(text(150, 366, "probe: U4's 5V pin", 9.5, style="italic"))
    # row 4: the 5 V loads
    for x in (110, 270, 470):
        b.append(dot(x, 375) if x != 110 and x != 470 else "")
        b.append(line([(x, 375), (x, 405)]))
    b.append(box(50, 405, 120, 40, "U16 AMS1117", "3.3 V for the ESP32", size=11, subsize=9.5))
    b.append(line([(110, 445), (110, 490)]))
    b.append(text(116, 472, "3V3_ESP", 10.5, weight="bold"))
    b.append(box(50, 490, 120, 44, "U13 ESP32-S3", "WROOM-1-N8R2", size=11.5, subsize=9.5))
    b.append(gate(205, 405, 130, "Q2 + Q3", "GPIO7  LORA_PWR"))
    b.append(line([(270, 455), (270, 495)], dash=True))
    b.append(text(276, 480, "5V_LORA", 10.5, weight="bold"))
    b.append(box(210, 495, 120, 44, "U18 E220", "C1 220 µF at VCC", size=11.5, subsize=9.5))
    b.append(box(410, 405, 120, 40, "U5 AMS1117", "3.3 V peripherals", size=11, subsize=9.5))
    b.append(line([(470, 445), (470, 470)]))
    b.append(line([(400, 470), (600, 470)]))
    b.append(text(478, 464, "3V3P", 11.5, weight="bold")); b.append(text(520, 464, "probe: U5 tab", 9.5, style="italic"))
    b.append(line([(430, 470), (430, 500)]))
    b.append(box(360, 500, 150, 58, "Peripherals", "U6 W5500 · U8 DS3231\nH9 OLED · U1 Qwiic", size=11.5,
                 subsize=9.5))
    b.append(dot(585, 470)); b.append(line([(585, 470), (585, 500)]))
    b.append(gate(530, 500, 110, "Q5 + Q6", "GPIO45  SX_PWR"))
    b.append(line([(585, 550), (585, 590)], dash=True))
    b.append(text(591, 575, "3V3_SX", 10.5, weight="bold"))
    b.append(box(530, 590, 110, 40, "U12 Core1262", "later; not fitted", size=11, subsize=9.5, dash=True))
    # LTE: straight from VBAT
    b.append(dot(730, 90)); b.append(line([(730, 90), (730, 405)]))
    b.append(gate(680, 405, 100, "Q7 + Q8", "GPIO46  LTE_PWR"))
    b.append(line([(730, 455), (730, 495)], dash=True))
    b.append(text(736, 480, "VBAT_LTE", 10.5, weight="bold"))
    b.append(box(680, 495, 100, 50, "EG800AK", "on H11 · C16 220 µF\nup to ~2 A bursts", size=11.5, subsize=9))
    b.append(text(680, 565, "Logic for its UART: LTE_IO\n= 1.8 V (U10, via R23) or\n3V3P (via R24). Fit one\nlink only, after §6.2.",
                  9.5))
    # legend
    lx, ly = 12, 575
    b.append('<rect x="%g" y="%g" width="300" height="76" rx="4" fill="#fff" stroke="%s" stroke-width="1"/>'
             % (lx, ly, INK))
    b.append(text(lx + 8, ly + 16, "Key", 11, weight="bold"))
    b.append(line([(lx + 10, ly + 32), (lx + 50, ly + 32)]))
    b.append(text(lx + 58, ly + 36, "rail, on whenever the board has power", 10))
    b.append(line([(lx + 10, ly + 50), (lx + 50, ly + 50)], dash=True))
    b.append(text(lx + 58, ly + 54, "rail switched by firmware (off at boot)", 10))
    b.append(text(lx + 10, ly + 70, "probe: …", 10, style="italic"))
    b.append(text(lx + 58, ly + 70, "where to put the meter (no test points on rev0)", 10))
    return svg(W, H, "".join(b))


def gate(x, y, w, parts, pin):
    """A firmware power switch: dashed outline, hatched label strip, the GPIO in words."""
    h = 50
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="4" fill="#fff" stroke="%s" stroke-width="1.6" '
            'stroke-dasharray="6 3"/>' % (x, y, w, h, INK)
            + '<rect x="%g" y="%g" width="%g" height="15" fill="url(#hatch)" stroke="%s" stroke-width="0.8"/>'
            % (x + 1, y + 1, w - 2, INK)
            + text(x + w / 2, y + 12, "SWITCH", 9.5, "middle", "bold", halo=True)
            + text(x + w / 2, y + 29, parts, 10.5, "middle", "bold")
            + text(x + w / 2, y + 43, pin, 9.5, "middle"))


# ---------------------------------------------------------- staged power-up ---
def powerup():
    W, H = 790, 760
    b = []
    steps = [
        ("§2", "Bare board", "meter only: rails to GND open,\nbattery pads, footprints vs parts", None),
        ("§3", "Stage A: power section", "all R and C, F1, D1, D2, Q1,\nU5, U16, U4, U7, U2, U3, U9",
         [("5.00 V into U3", "limit 100 mA", "rails, then USB-C too"),
          ("3.70 V into U9", "limit 100 mA", "cell path; sweep down to the cut-off")]),
        ("§4", "Stage B: ESP32-S3", "U13 (hot air on its ground\npad), D3, SW1, SW2, H14",
         [("5.00 V into U3 or USB", "limit 150 mA", "strap levels, then flash + hello")]),
        ("§5", "Stage C: E220 radio", "Q2, Q3, C1, the 1 × 7 strip\nantenna on before power",
         [("5.00 V into U3", "500 mA; T30D 1.2 A", "switch, config mode, leaf link")]),
        ("§6", "Stage D: LTE", "Q7–Q11, U10, C16, H11;\nR23/R24 after measuring",
         [("3.70 V into U9 (or cells)", "limit 2.5 A", "never USB alone: VBAT feeds the module")]),
        ("§7", "Stage E + F: the rest, then cells", "W5500, RTC, OLED strips;\nBT1 holder last (back)",
         [("cells in, then 5 V", "limit 1.5 A", "charge current, hand-over")]),
        ("§8", "Full system", "provision, install, leaf → cloud",
         [("5 V + cells", "as deployed", "bench, normal, mains pull, WiFi pull")]),
        ("§9", "Power budget", "each configuration, each gate",
         [("3.70 V into U9", "no 5 V", "the supply's current = the cells' current")]),
    ]
    y = 14
    for i, (sec, title, what, powers) in enumerate(steps):
        h = 62 if not powers or len(powers) == 1 else 92
        b.append(box(60, y, 300, h, "", "", sw=1.6))
        b.append(chip(68, y + 8, "SOLDER" if i not in (0, 6, 7) else ("CHECK" if i == 0 else "TEST"), True, 9.5))
        b.append(text(140, y + 21, title, 12.5, weight="bold"))
        b.append(text(68, y + 40, what, 10.5))
        b.append(text(30, y + 26, sec, 13, "middle", "bold"))
        if powers:
            py = y
            for (supply, limit, why) in powers:
                b.append(line([(360, py + 31), (420, py + 31)], sw=1.6, arrow=True))
                b.append('<rect x="420" y="%g" width="350" height="%g" rx="4" fill="url(#hatch2)" stroke="%s" '
                         'stroke-width="1.6"/>' % (py + 4, 54, INK))
                b.append('<rect x="426" y="%g" width="338" height="42" fill="#fff"/>' % (py + 10))
                b.append(chip(430, py + 13, "POWER", False, 9.5))
                b.append(text(490, py + 25, supply, 12, weight="bold"))
                b.append(text(660, py + 25, limit, 11, weight="bold"))
                b.append(text(432, py + 45, why, 10.5))
                py += 58 if len(powers) > 1 else 0
        if i < len(steps) - 1:
            b.append(line([(210, y + h), (210, y + h + 22)], sw=1.8, arrow=True))
        y += h + 22
    b.append(text(430, y - 4, "Raise a limit only after the stage at the lower limit passed.", 10.5, style="italic"))
    return svg(W, y + 6, "".join(b))


# ------------------------------------------------------------- strap pins ---
def straps():
    W, H = 790, 520
    b = []
    # the module
    mx, my, mw, mh = 300, 40, 190, 330
    b.append('<rect x="%g" y="%g" width="%g" height="%g" rx="3" fill="url(#dots)" stroke="%s" stroke-width="2"/>'
             % (mx, my, mw, mh, INK))
    b.append('<rect x="%g" y="%g" width="%g" height="48" fill="url(#hatch)" stroke="%s" stroke-width="1"/>'
             % (mx, my, mw, INK))
    b.append(text(mx + mw / 2, my + 29, "antenna end", 10.5, "middle", "bold", halo=True))
    b.append('<rect x="%g" y="%g" width="%g" height="52" fill="#fff" stroke="%s" stroke-width="1"/>'
             % (mx + 30, my + 145, mw - 60, INK))
    b.append(text(mx + mw / 2, my + 163, "U13", 13, "middle", "bold"))
    b.append(text(mx + mw / 2, my + 178, "ESP32-S3-WROOM-1", 9.5, "middle"))
    b.append(text(mx + mw / 2, my + 190, "N8R2 · 3.3 V flash", 9.5, "middle"))

    def left(y, pin, parts, level):
        b.append(line([(mx, y), (mx - 40, y)], sw=1.6))
        b.append(text(mx + 6, y + 4, pin, 10.5, weight="bold", halo=True))
        b.append(box(20, y - 22, 240, 44, "", "", sw=1.2))
        b.append(text(28, y - 6, parts, 10.5, weight="bold"))
        b.append(text(28, y + 11, level, 10))

    left(110, "EN", "R30 10 k up · C23 1 µF · SW1 RESET", "reads 3.3 V running, 0 V while RESET held")
    left(170, "GPIO0", "R31 10 k up · SW2 BOOT to GND", "1 at reset = run   ·   0 at reset = download")
    left(250, "GPIO45", "R20 100 k down · gates Q5/Q6 SX_PWR", "MUST be 0 at reset: selects 3.3 V flash")
    left(310, "GPIO46", "R22 100 k down · gates Q7/Q8 LTE_PWR", "0 at reset: needed for download; LTE off")

    def right(y, pin, parts, level):
        b.append(line([(mx + mw, y), (mx + mw + 40, y)], sw=1.6))
        b.append(text(mx + mw - 6, y + 4, pin, 10.5, "end", "bold", halo=True))
        b.append(box(530, y - 22, 245, 44, "", "", sw=1.2))
        b.append(text(538, y - 6, parts, 10.5, weight="bold"))
        b.append(text(538, y + 11, level, 10))

    right(110, "GPIO19/20", "USB D−/D+ via D3 → U2 USB-C", "USB-Serial/JTAG = /dev/cu.usbmodem*")
    right(170, "GPIO43/44", "UART0 → H14 (GND, TX, RX)", "fallback flash: 3.3 V USB-UART")
    right(250, "GPIO7", "100 k down · gates Q2/Q3 LORA_PWR", "0 at reset: E220 unpowered")
    right(310, "GPIO36", "R25 down · Q9 drives LTE PWRKEY", "0 at reset: KEY released")

    # boot mode table
    ty = 395
    b.append(text(20, ty, "Boot mode at the moment RESET is released", 12, weight="bold"))
    rows = [("GPIO0", "GPIO46", "GPIO45", "Result"),
            ("1 (R31)", "0 (R22)", "0 (R20)", "runs the firmware in flash (normal)"),
            ("0 (BOOT held)", "0 (R22)", "0 (R20)", "ROM download mode: esptool over USB or H14"),
            ("any", "any", "1", "1.8 V flash selected: N8R2 flash won't read. Check R20.")]
    cx = [20, 140, 250, 360]
    for i, r in enumerate(rows):
        yy = ty + 22 + i * 22
        for j, c in enumerate(r):
            b.append(text(cx[j] + 4, yy, c, 10.5, weight="bold" if i == 0 else "normal"))
        b.append(line([(20, yy + 7), (775, yy + 7)], sw=1.3 if i == 0 else 0.6))
    return svg(W, ty + 22 + len(rows) * 22, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {"rails.svg": rails(), "powerup.svg": powerup(), "straps.svg": straps()}
    try:
        import board_views
        figs.update(board_views.all_views())
    except ImportError:
        pass
    for name, s in figs.items():
        write(os.path.join(OUT, name), s)
        print("coordinator_figs: figs/coordinator/" + name)


if __name__ == "__main__":
    main()
