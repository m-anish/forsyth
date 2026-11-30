#!/usr/bin/env python3
"""Board A rev0 assembly tracker: landscape A4, four boards side by side.

    python3 hardware/boards/guides/board_a_solder_sheet.py      # -> hardware/boards/board-a-solder-sheet.pdf
    BOARDS=6 python3 hardware/boards/guides/board_a_solder_sheet.py

The parts, the stages and the solder order come from board_a_parts.py, which reads the
EasyEDA BOM and pick-and-place. If the BOM gains, loses or renames a part, the build stops
and names it, so the sheet can never quietly miss a component.

The passes are the bring-up guide's (board-a-bringup.md): the top side in two hot-plate
zones, then the back and the through-hole parts by iron, then the radio once its rail has
measured right. The last page maps every part and the zone line.
Printed in black and white it loses nothing: boxes are outlined, passes are named.
"""
import html
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_a_parts as A  # noqa: E402

OUT_PDF = os.path.join(A.REPO, "hardware", "boards", "board-a-solder-sheet.pdf")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
BOARDS = int(os.environ.get("BOARDS", "4"))
e = html.escape

CSS = r"""
@page { size: A4 landscape; margin: 9mm 9mm 11mm;
  @bottom-left { content: "Forsyth Board A rev0 · assembly tracker · passes and checks: hardware/boards/board-a-bringup.pdf";
    font: 7pt "IBM Plex Sans", Helvetica, sans-serif; color: #555; }
  @bottom-right { content: "page " counter(page) " / " counter(pages); font: 600 7pt "IBM Plex Mono", Menlo, monospace; } }
:root { --fg: #15191f; --muted: #4f5866; --rule: #8b95a3; --light: #c7cdd6; --soft: #eef2f6;
  --display: "Fraunces", Georgia, serif; --body: "IBM Plex Sans", Helvetica, Arial, sans-serif;
  --mono: "IBM Plex Mono", Menlo, monospace; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; color: var(--fg); font: 7.6pt/1.3 var(--body); }
header { display: grid; grid-template-columns: 1fr auto; gap: 6mm; align-items: end;
  border-bottom: 1.4pt solid var(--fg); padding-bottom: 2mm; margin-bottom: 2.5mm; }
h1 { font: 600 16pt/1.1 var(--display); margin: 0 0 1mm; }
.lede { color: var(--muted); max-width: 170mm; margin: 0; }
.ids { display: grid; grid-template-columns: repeat(var(--n), 34mm); gap: 1.6mm; }
.id { border: 0.8pt solid var(--fg); padding: 1mm 1.4mm; }
.id b { font: 600 9pt var(--display); display: block; }
.id span { display: flex; gap: 1mm; color: var(--muted); font-size: 6.6pt; margin-top: 1.2mm; }
.id span i { flex: 1; border-bottom: 0.6pt solid var(--rule); font-style: normal; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
thead th { font: 600 7pt var(--body); text-align: left; padding: 1mm 1.2mm; border-bottom: 1pt solid var(--fg);
  text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
thead th.b { text-align: center; color: var(--fg); font: 600 8.5pt var(--display); text-transform: none; letter-spacing: 0; }
td { vertical-align: top; padding: 1mm 1.2mm; border-bottom: 0.5pt solid var(--light); }
td.b { border-left: 0.6pt solid var(--rule); }
tr.stage td { background: var(--fg); color: #fff; padding: 1.4mm 1.6mm; break-after: avoid; }
tr.stage b { font: 600 10.5pt var(--display); margin-right: 2.5mm; }
tr.stage .sw { display: inline-block; width: 3.4mm; height: 3.4mm; border: 0.6pt solid #fff; vertical-align: -0.6mm; margin-right: 1.6mm; }
tr.stage em { font-style: normal; opacity: 0.85; }
tr.step td { background: var(--soft); border-top: 0.6pt solid var(--rule); border-bottom: 0.6pt solid var(--rule);
  padding: 0.9mm 1.2mm; break-after: avoid; }
tr.step b { font: 600 8.6pt var(--display); margin-right: 2mm; }
tr.step .n { font: 600 7.6pt var(--mono); margin-right: 1.5mm; }
tr.step em { color: var(--muted); font-style: italic; }
tr.checkhead td { border-top: 0.9pt solid var(--fg); padding-top: 1.2mm; break-after: avoid; }
tr.checkhead b { font: 600 8.6pt var(--display); margin-right: 2mm; }
tr.checkhead em { color: var(--muted); font-style: italic; }
tr.check td { border-bottom: 0.5pt dashed var(--rule); }
tr { break-inside: avoid; }
.val { font-weight: 600; }
.sub { color: var(--muted); font-size: 6.6pt; display: block; }
.mono { font-family: var(--mono); }
.qty { font: 600 7.4pt var(--mono); }
.kit { display: inline-flex; align-items: center; gap: 0.8mm; color: var(--muted); font: 6.6pt var(--mono); margin-top: 0.6mm; white-space: nowrap; }
.box { display: inline-block; width: 2.9mm; height: 2.9mm; border: 0.75pt solid var(--fg); vertical-align: -0.6mm; background: #fff; }
.ds { display: flex; flex-wrap: wrap; gap: 0.7mm 1.6mm; }
.ds span { display: inline-flex; align-items: center; gap: 0.6mm; font: 600 6.9pt var(--mono); white-space: nowrap; }
.wi { display: flex; align-items: flex-end; gap: 0.8mm; font: 6.6pt var(--mono); color: var(--muted); }
.wi i { flex: 1; height: 4.2mm; border: 0.75pt solid var(--fg); background: #fff; }
.tag { font: 600 6pt var(--mono); border: 0.6pt solid var(--fg); padding: 0 0.7mm; margin-left: 1mm; vertical-align: 0.2mm; }
.nf { margin-top: 2.5mm; font-size: 7pt; color: var(--muted); border-top: 0.6pt solid var(--rule); padding-top: 1.2mm; }
.nf b { color: var(--fg); font-family: var(--mono); }
.done td { border-top: 1.2pt solid var(--fg); padding-top: 1.6mm; }
.notes { height: 15mm; }
.map { break-before: page; }
.map h2 { font: 600 13pt/1.1 var(--display); margin: 0 0 0.6mm; }
.map p { margin: 0 0 1.5mm; color: var(--muted); max-width: 250mm; }
.map h3 { font: 600 9pt var(--display); margin: 1mm 0 0.5mm; }
.map svg { display: block; }
.map .lower { display: grid; grid-template-columns: auto 1fr; gap: 8mm; align-items: start; }
.legend { display: grid; gap: 1.4mm; margin-top: 6mm; }
.legend span { display: flex; align-items: center; gap: 1.6mm; font-size: 8pt; }
.legend i { width: 6mm; height: 3.6mm; border: 0.6pt solid #222; display: inline-block; }
.legend b { font: 600 8pt var(--mono); width: 4mm; text-align: right; }
"""

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600'
         '&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:ital,wght@0,400;0,600;1,400&display=swap">')


def board_cells(inner):
    return "".join('<td class="b">%s</td>' % inner for _ in range(BOARDS))


def part_row(parts, des, note):
    ds = des.split()
    p = parts[ds[0]]
    side = '<span class="tag">BACK</span>' if p["side"] == "back" else ""
    value = " / ".join(dict.fromkeys(parts[d]["value"] for d in ds))
    pkg = e(p["package"]) + (' · <span class="mono">%s</span>' % e(p["mpn"]) if p["mpn"] else "")
    part = ('<span class="val">%s</span>%s<span class="sub">%s</span><span class="sub mono">%s</span>'
            % (e(value), side, pkg, e(p["lcsc"] or "not in LCSC order")))
    qty = ('<span class="qty">%d</span><br><span class="kit"><span class="box"></span>×%d = %d</span>'
           % (len(ds), BOARDS, len(ds) * BOARDS))
    boxes = '<div class="ds">%s</div>' % "".join('<span><span class="box"></span>%s</span>' % e(d) for d in ds)
    return ('<tr><td>%s</td><td>%s</td><td class="mono" style="font-weight:600">%s</td><td>%s</td>%s</tr>'
            % (part, qty, e(" ".join(ds)), e(note), board_cells(boxes)))


def board_map(parts):
    stage = A.stage_of(parts)
    nf = {d for d, _ in A.NOT_FITTED}

    def style(d):
        if d in nf:
            return ("nf", None)
        return ("on", A.STAGE_TINT[stage[d]]) if d in stage else None

    legend = "".join('<span><b>%d</b><i style="background:%s"></i>%s</span>' % (i + 1, A.STAGE_TINT[i], e(st["title"]))
                     for i, st in enumerate(A.stages(parts)))
    return """<section class="map">
<h2>Where each part goes</h2>
<p>Drawn from the gerbers JLC made the board from, with every part's body placed from the pick-and-place file and
tinted by its pass. The dashed line splits the two hot-plate zones. A black dot marks pin 1 on the ICs and transistors. Polarity on diodes, LEDs and electrolytics
follows the silk band on the board itself.</p>
<h3>Top (component side)</h3>
%s
<div class="lower"><div><h3>Back, seen with the board turned over left to right</h3>%s</div>
<div class="legend"><h3>Passes</h3>%s</div></div>
</section>""" % (A.draw("top", parts, style, 250, 2.3, split=True, margin=(5.0, 3.0)),
                  A.draw("back", parts, style, 118, 2.1), legend)


def render(parts):
    placed = A.check_coverage(parts)
    rows, n = [], 0
    cols = 4 + BOARDS
    passes = A.stages(parts)
    for i, st in enumerate(passes):
        rows.append('<tr class="stage"><td colspan="%d"><span class="sw" style="background:%s"></span>'
                    '<b>Pass %d · %s</b><em>%s Guide %s.</em></td></tr>'
                    % (cols, A.STAGE_TINT[i], i + 1, e(st["title"]), e(st["adds"]), st["guide"]))
        for title, hint, items in st["steps"]:
            n += 1
            rows.append('<tr class="step"><td colspan="%d"><span class="n">%d</span><b>%s</b><em>%s</em></td></tr>'
                        % (cols, n, e(title), e(hint)))
            rows += [part_row(parts, des, note) for des, note in items]
        rows.append('<tr class="checkhead"><td colspan="%d"><b>Pass %d checks</b><em>Details in guide %s.</em></td></tr>'
                    % (cols, i + 1, st["guide"]))
        for what, unit in st["check"]:
            cell = ('<div class="wi"><i></i>%s</div>' % e(unit)) if unit else '<span class="box"></span>'
            rows.append('<tr class="check"><td colspan="4">%s</td>%s</tr>' % (e(what), board_cells(cell)))

    rows.append('<tr class="done"><td colspan="4"><b>Done</b> · flux washed off (IPA), final look under the loupe, '
                'board ID written on the silk</td>%s</tr>' % board_cells(
                    '<span class="box"></span> <span class="sub" style="display:inline">date</span>'))
    rows.append('<tr><td colspan="4" style="color:var(--muted)">Notes: bodges, swapped parts, anything odd</td>%s</tr>'
                % board_cells('<div class="notes"></div>'))

    zl, zr = A.zone_extent(parts, True), A.zone_extent(parts, False)
    ids = "".join('<div class="id"><b>Board %d</b><span>ID <i></i></span><span>STATION_ID <i></i></span></div>'
                  % (i + 1) for i in range(BOARDS))
    nf = " ".join('<b>%s</b> %s' % (e(d), e(t)) for d, t in A.NOT_FITTED)
    head_boards = "".join('<th class="b">Board %d</th>' % (i + 1) for i in range(BOARDS))
    return """<!doctype html><html><head><meta charset="utf-8"><title>Board A rev0 — assembly tracker</title>
%s<style>%s</style></head><body style="--n:%d">
<header><div><h1>Board A rev0 · assembly tracker</h1>
<p class="lede">%d parts per board in %d passes. The top side goes on with paste in two hot-plate zones, split
between U1 and R15 (last page): left zone pads span %.0f x %.0f mm, right %.0f x %.0f mm. Then the back caps and
through-hole parts by iron, and the E220 last, after its 5 V rail measures right (guide §4). Do each pass on all %d
boards before the next. Within a zone, place finest pitch first and tallest last. Tick each designator as it goes
down; the box beside the quantity is for kitting.</p></div>
<div class="ids">%s</div></header>
<table><colgroup><col style="width:45mm"><col style="width:18mm"><col style="width:21mm"><col>%s</colgroup>
<thead><tr><th>Part</th><th>Qty</th><th>Ref</th><th>Notes</th>%s</tr></thead>
<tbody>%s</tbody></table>
<p class="nf">On the BOM, normally not fitted: %s</p>
%s
</body></html>""" % (FONTS, CSS, BOARDS, len(placed), len(passes), zl[1] - zl[0], zl[3] - zl[2],
                     zr[1] - zr[0], zr[3] - zr[2], BOARDS, ids,
                     '<col style="width:35mm">' * BOARDS, head_boards, "\n".join(rows), nf, board_map(parts))


def main():
    page = render(A.load_parts())
    if not os.path.exists(CHROME):
        sys.exit("solder sheet: no Chrome at %s (set CHROME=...)" % CHROME)
    fd, tmp = tempfile.mkstemp(suffix=".html", prefix="solder-sheet-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(page)
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--run-all-compositor-stages-before-draw", "--virtual-time-budget=15000",
                        "--print-to-pdf=" + OUT_PDF, "file://" + tmp],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        if os.environ.get("KEEP_HTML"):
            print("solder sheet: html kept at " + tmp)
        else:
            os.unlink(tmp)
    print("solder sheet: " + os.path.relpath(OUT_PDF, A.REPO))


if __name__ == "__main__":
    main()
