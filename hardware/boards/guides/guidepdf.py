#!/usr/bin/env python3
"""guidepdf.py — turn a board bring-up guide (markdown) into an A4 PDF to print and tick.

    uv run --with markdown hardware/boards/guides/guidepdf.py hardware/boards/coordinator-bringup.md

writes coordinator-bringup.pdf next to the .md. GUIDE_KEEP_HTML=1 also keeps the HTML it printed
(in the system temp folder; the path is printed).
The markdown stays the source: it reads fine on GitHub, and this adds the paper furniture.
Styling follows the station assembly guide (hardware/enclosures/station/assembly.py:
Fraunces headings, IBM Plex body, #3d6a93 accent, page x / y in the margin), drawn so a
black-and-white print loses nothing: boxes, rules and text, never colour alone.

Markdown dialect (all of it degrades to plain text on GitHub):

    - [ ] Do the thing           a printed tick box (also `[ ]` anywhere in a table cell)
    [[V | 3.20–3.40 V]]           a write-in blank, unit after it, expected range beside it
    [[mA | measure]]              a blank for a number nobody has measured yet ("first board: record it")
    [[ ]]                         a bare blank, for free text (an AT reply, a serial number)
                                  (inside a table, a `|` would split the cell: write [[V]] there
                                  and give the expected range its own column)
    <!-- signoff: Stage A -->     a "Stage A done · by · date" sign-off line
    <!-- pagebreak -->            start a new page
    > **Warning:** …               a boxed warning (any blockquote; bold first word is the label)

The first `# heading` and everything before the first `## heading` make the cover. Each
`## heading` starts a new page and carries its own name, so a loose page still says what
stage it belongs to.

PDF by headless Chrome, as hardware/enclosures/station/make-pdfs.sh does; set CHROME= to
point elsewhere. The figures are separate SVG files that the markdown links to.
"""
import html
import os
import re
import subprocess
import sys
import tempfile

import markdown

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600'
         '&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:ital,wght@0,400;0,600;1,400&display=swap">')

CSS = r"""
@page { size: A4; margin: 13mm 13mm 15mm;
  @bottom-left { content: var(--foot); font: 7.5pt "IBM Plex Sans", Helvetica, sans-serif; color: #555; }
  @bottom-right { content: "page " counter(page) " / " counter(pages); font: 600 7.5pt "IBM Plex Mono", Menlo, monospace;
    color: #222; } }
@page :first { @bottom-left { content: none; } @bottom-right { content: none; } }
:root { --fg: #15191f; --muted: #4f5866; --rule: #8b95a3; --light: #c7cdd6; --accent: #3d6a93; --soft: #eef2f6;
  --display: "Fraunces", Georgia, "Times New Roman", serif;
  --body: "IBM Plex Sans", -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { background: #fff; color: var(--fg); font: 9.3pt/1.42 var(--body); margin: 0; }
.wrap { max-width: 184mm; margin: 0 auto; }
h1, h2, h3, h4 { font-family: var(--display); font-weight: 600; line-height: 1.2; text-wrap: balance;
  break-after: avoid; page-break-after: avoid; }
h2 { break-before: page; font-size: 17pt; margin: 0 0 3mm; padding: 1mm 0 2mm;
  border-bottom: 1.6px solid var(--fg); display: flex; align-items: baseline; gap: 3mm; }
h2 .sec { font: 600 8pt var(--mono); color: #fff; background: var(--fg); padding: 0.6mm 2mm; border-radius: 1mm;
  letter-spacing: 0.04em; }
h3 { font-size: 12pt; margin: 5mm 0 1.5mm; padding-top: 1.5mm; border-top: 0.8px solid var(--light); }
h4 { font-size: 10pt; margin: 3.5mm 0 1mm; }
p { margin: 1.2mm 0 2mm; }
a { color: inherit; text-decoration: none; border-bottom: 0.5px dotted var(--rule); }
code { font: 8.2pt var(--mono); background: var(--soft); padding: 0 0.6mm; border-radius: 0.5mm; }
pre { font: 7.9pt/1.38 var(--mono); background: #f6f7f9; border: 0.8px solid var(--light); border-left: 2.4px solid var(--fg);
  padding: 2mm 3mm; white-space: pre-wrap; overflow-wrap: anywhere; break-inside: avoid; margin: 1.5mm 0 3mm; }
pre code { background: none; padding: 0; font-size: inherit; }
ul, ol { margin: 1mm 0 2.5mm; padding-left: 6mm; }
li { margin: 0.5mm 0; }
li > ul, li > ol { margin: 0.5mm 0 1mm; }
strong { font-weight: 600; }
hr { border: 0; border-top: 0.8px solid var(--light); margin: 4mm 0; }

/* tick boxes: a real square, readable in any print */
.box { display: inline-block; width: 3.9mm; height: 3.9mm; border: 1.3px solid var(--fg); border-radius: 0.5mm;
  vertical-align: -0.8mm; background: #fff; flex: none; }
li.task { list-style: none; position: relative; margin-left: -5.2mm; padding-left: 5.8mm; }
li.task > .box:first-child, li.task > p:first-child > .box:first-child { position: absolute; left: 0; top: 0.55mm; }
li.task > p { margin: 0; }
td .box { margin: 0 auto; display: block; }
td.tick, th.tick { width: 7mm; text-align: center; }

/* write-in blanks */
.blank { display: inline-flex; align-items: baseline; gap: 1mm; white-space: nowrap; }
.blank .line { display: inline-block; min-width: 17mm; border-bottom: 1px solid var(--fg); height: 4.2mm; }
.blank.wide .line { min-width: 50mm; }
.blank .unit { font-weight: 600; }
.blank .exp { font-size: 7.4pt; color: var(--muted); border: 0.7px solid var(--rule); border-radius: 0.8mm;
  padding: 0 1mm; white-space: nowrap; }
.blank .exp::before { content: "expect "; font-style: italic; }
.blank .exp.new { border-style: dashed; font-style: italic; }
.blank .exp.new::before { content: ""; }
td.exp-col { white-space: nowrap; }

/* sign-off line per stage */
.signoff { break-before: avoid; display: flex; gap: 6mm; align-items: flex-end; margin: 4mm 0 2mm; padding: 2mm 3mm;
  border: 1.3px solid var(--fg); border-radius: 1.2mm; break-inside: avoid; font-size: 8.6pt; }
.signoff b { font-family: var(--display); font-size: 10pt; margin-right: auto; display: flex; align-items: center; gap: 2mm; }
.signoff span { display: inline-flex; align-items: flex-end; gap: 1.5mm; }
.signoff i { display: inline-block; width: 28mm; border-bottom: 1px solid var(--fg); height: 5mm; font-style: normal; }

/* tables */
table { width: 100%; border-collapse: collapse; margin: 1.5mm 0 3.5mm; font-size: 8.3pt;
  font-variant-numeric: tabular-nums; }
thead { display: table-header-group; }
th { text-align: left; font-size: 7.4pt; text-transform: uppercase; letter-spacing: 0.04em; font-weight: 600;
  border-bottom: 1.3px solid var(--fg); padding: 1mm 1.5mm; vertical-align: bottom; }
td { border-bottom: 0.7px solid var(--light); padding: 1.3mm 1.5mm; vertical-align: top; }
tr { break-inside: avoid; page-break-inside: avoid; }

/* warnings: a ruled box with a word label, not a tint */
blockquote { margin: 2.5mm 0 3mm; padding: 2mm 3mm 2mm 3mm; border: 1.3px solid var(--fg); border-left-width: 4px;
  border-radius: 1mm; break-inside: avoid; }
blockquote p { margin: 0.8mm 0; }

/* figures */
figure { margin: 2.5mm 0 4mm; break-inside: avoid; text-align: center; }
figure img { max-width: 100%; max-height: 205mm; }
figure.half img { max-height: 110mm; }
figcaption { font-size: 7.8pt; color: var(--muted); margin-top: 1.2mm; text-align: left; }
figcaption b { color: var(--fg); }
.pagebreak { break-after: page; }
.keep { break-inside: avoid; }

/* cover */
.cover { min-height: 262mm; display: flex; flex-direction: column; break-after: page; }
.cover .kicker { font: 600 8pt var(--mono); letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted);
  margin-top: 8mm; }
.cover h1 { font-size: 30pt; margin: 3mm 0 4mm; letter-spacing: -0.01em; }
.cover .body { font-size: 9.6pt; }
.cover .body blockquote { font-size: 9.6pt; }
.cover nav { margin-top: auto; border-top: 1.6px solid var(--fg); padding-top: 3mm; }
.cover nav h4 { margin: 0 0 1.5mm; }
.cover nav ol { columns: 2; column-gap: 8mm; font-size: 8.8pt; margin: 0; padding-left: 0; list-style: none; }
.cover nav li { break-inside: avoid; }
.cover nav .pg { color: var(--muted); }
.cover .who { display: flex; gap: 8mm; margin: 4mm 0 2mm; font-size: 8.6pt; }
.cover .who span { display: inline-flex; align-items: flex-end; gap: 1.5mm; }
.cover .who i { display: inline-block; width: 38mm; border-bottom: 1px solid var(--fg); height: 5mm; }
"""

_BLANK = re.compile(r"\[\[(.*?)\]\]")
_SIGNOFF = re.compile(r"<!--\s*signoff:\s*(.*?)\s*-->")


def _blank(m):
    inner = m.group(1).strip()
    if "|" in inner:
        unit, exp = (s.strip() for s in inner.split("|", 1))
    else:
        unit, exp = inner, ""
    unit = unit.strip("_ ").strip()
    wide = not unit and not exp
    out = '<span class="blank%s"><span class="line"></span>' % (" wide" if wide else "")
    if unit:
        out += '<span class="unit">%s</span>' % unit
    if exp.lower() == "measure":
        out += '<span class="exp new">first board: record it</span>'
    elif exp:
        out += '<span class="exp">%s</span>' % exp
    return out + "</span>"


def _signoff(m):
    name = html.escape(m.group(1))
    return ('<div class="signoff"><b><span class="box"></span>%s done</b>'
            '<span>by <i></i></span><span>date <i></i></span></div>' % name)


def _outside_code(text, fn):
    """Apply fn to the parts of an HTML string that are not inside <pre> or <code>."""
    parts = re.split(r"(<pre[\s\S]*?</pre>|<code>[\s\S]*?</code>)", text)
    return "".join(p if p.startswith(("<pre", "<code>")) else fn(p) for p in parts)


def _furnish(body):
    """Tick boxes, blanks, sign-offs and page breaks, on rendered HTML outside code."""
    def fix(s):
        s = _BLANK.sub(_blank, s)          # first: a bare blank [[ ]] contains "[ ]"
        s = re.sub(r"<li>\s*\[ \]\s*", '<li class="task"><span class="box"></span>', s)
        s = re.sub(r"<li>(\s*<p>)\s*\[ \]\s*", r'<li class="task">\1<span class="box"></span>', s)
        s = re.sub(r"<td>\s*\[ \]\s*</td>", '<td class="tick"><span class="box"></span></td>', s)
        s = re.sub(r"<th>\s*(✓|tick)?\s*</th>", lambda m: '<th class="tick">%s</th>' % (m.group(1) or ""), s)
        s = s.replace("[ ]", '<span class="box"></span>')
        s = _SIGNOFF.sub(_signoff, s)
        s = re.sub(r"<!--\s*pagebreak\s*-->", '<div class="pagebreak"></div>', s)
        return s
    body = _outside_code(body, fix)
    # a markdown image alone in a paragraph becomes a figure with its alt text as caption
    def fig(m):
        alt, src, cls = m.group(1), m.group(2), ""
        if alt.startswith("half:"):
            cls, alt = ' class="half"', alt[5:].strip()
        cap = re.sub(r"^([^.:]+[.:])", r"<b>\1</b>", alt)
        return '<figure%s><img src="%s" alt=""><figcaption>%s</figcaption></figure>' % (cls, src, cap)
    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]*)"\s*/?></p>', fig, body)
    # number the sections on their headers: "§3" chip, so a loose page says where it is
    body = re.sub(r"<h2 id=\"([^\"]*)\">(\d+)\.\s*", r'<h2 id="\1"><span class="sec">§\2</span>', body)
    return body


def _loosen_lists(src):
    """Make GitHub-style lists parse the same in Python-Markdown, outside fenced code:
    a blank line before a list that follows a paragraph; 2-space nested items indented to 4;
    and a separator between a plain list and a tick-box list that follows it, so they don't
    merge into one loose list."""
    out, fence, prev, last_item = [], False, "", None
    for ln in src.split("\n"):
        if ln.lstrip().startswith("```"):
            fence = not fence
        if not fence:
            m = re.match(r"^ {2,3}(- |\* |\d+\. )", ln)
            if m:
                ln = "    " + ln.lstrip()
            is_item = re.match(r"(- |\* |\d+\. )", ln)
            prev_item = re.match(r"\s*(- |\* |\d+\. )", prev) or prev.startswith(" ")
            if is_item and prev.strip() and not prev_item and not prev.startswith(("|", ">", "<!--")):
                out.append("")
            if is_item:
                task = ln.startswith("- [ ]")
                if last_item is not None and not prev.strip() and task != last_item:
                    out += ["<!-- -->", ""]
                last_item = task
            elif ln.strip() and not ln.startswith(" "):
                last_item = None
        out.append(ln)
        prev = ln
    return "\n".join(out)


def render(md_path):
    src = _loosen_lists(open(md_path, encoding="utf-8").read())
    title_m = re.search(r"^# (.+)$", src, re.M)
    title = title_m.group(1).strip() if title_m else os.path.basename(md_path)
    first_h2 = re.search(r"^## ", src, re.M)
    cover_md = src[:first_h2.start()] if first_h2 else ""
    rest_md = src[first_h2.start():] if first_h2 else src
    if title_m:
        cover_md = cover_md.replace(title_m.group(0), "", 1)

    exts = ["tables", "fenced_code", "toc", "sane_lists", "attr_list"]
    md = markdown.Markdown(extensions=exts, extension_configs={"toc": {"toc_depth": "2"}})
    body = _furnish(md.convert(rest_md))
    toc = md.toc_tokens
    cover_body = _furnish(markdown.markdown(cover_md, extensions=exts))

    kicker = os.environ.get("GUIDE_KICKER", "Forsyth weather mesh · bring-up guide")
    items = "".join('<li><a href="#%s">%s</a></li>' % (t["id"], html.unescape(t["name"])) for t in toc)
    foot = os.environ.get("GUIDE_FOOT", title)
    page = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><base href="%(base)s"><title>%(title)s</title>%(fonts)s
<style>%(css)s :root { --foot: "%(foot)s"; }</style></head><body><div class="wrap">
<section class="cover"><div class="kicker">%(kicker)s</div><h1>%(title)s</h1>
<div class="who"><span>Board serial <i></i></span><span>Builder <i></i></span><span>Started <i></i></span></div>
<div class="body">%(cover)s</div>
<nav><h4>Contents</h4><ol>%(items)s</ol></nav></section>
%(body)s</div></body></html>""" % {
        "base": "file://" + os.path.dirname(os.path.abspath(md_path)) + "/",
        "title": html.escape(title), "fonts": FONTS, "css": CSS, "foot": foot.replace('"', "'"),
        "kicker": html.escape(kicker), "cover": cover_body, "items": items, "body": body}
    return page


def to_pdf(md_path, page):
    if not os.path.exists(CHROME):
        sys.exit("guidepdf: no Chrome at %s (set CHROME=...)" % CHROME)
    pdf = os.path.abspath(os.path.splitext(md_path)[0] + ".pdf")
    fd, tmp = tempfile.mkstemp(suffix=".html", prefix="guidepdf-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(page)
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--run-all-compositor-stages-before-draw", "--generate-pdf-document-outline",
                        "--allow-file-access-from-files", "--virtual-time-budget=15000",
                        "--print-to-pdf=" + pdf, "file://" + tmp],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        if os.environ.get("GUIDE_KEEP_HTML"):
            print("guidepdf: html kept at " + tmp)
        else:
            os.unlink(tmp)
    print("guidepdf: " + os.path.relpath(pdf))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        to_pdf(p, render(p))
