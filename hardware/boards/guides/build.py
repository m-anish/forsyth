#!/usr/bin/env python3
"""Build a printable A4 PDF bring-up guide from its markdown source.

    python3 hardware/boards/guides/build.py board-b-bringup          # -> hardware/boards/board-b-bringup.pdf
    python3 hardware/boards/guides/build.py board-b-bringup --gray   # also greyscale page PNGs to check
    python3 hardware/boards/guides/build.py --all                    # every guide listed in GUIDES

The markdown in hardware/boards/<name>.md stays the source; edit it, then rebuild.
No pip packages: a small markdown subset is converted here, and headless Chrome
prints the PDF (the same route as hardware/enclosures/station/make-pdfs.sh).
This is the only guide builder; guidepdf.py (Python-Markdown) was folded in on 2026-12-01.

Figures come two ways. Drawn in code: guides/<name with - as _>_figs.py, a module with
FIGS = {"id": function() -> "<svg ...>"}, placed with ![fig:id](Caption). Or as files a
script writes beforehand (coordinator_figs.py), placed with ![Caption](path/to.svg).

The markdown subset, plus the print extras:

    # Title                      the cover (everything before the first ## goes on it)
    ## 3. Cables                 a stage: starts a new page, headed "Stage 3"
                                 ("Section 3" when the title already says "Stage A: ...")
    ### 3.1 Test crimp           a step group
    - [ ] Do this                a tick box (also "1. [ ] ..." numbered)
    [ ] in a table cell          a tick box
    [[uA | <= 10 uA]]            a write-in box with its unit and expected value
    [[mA | measure]]             a value nobody has measured yet: "first board: record it"
    [[ ]]                        a wide blank for free text (an AT reply, a serial number)
    [[sign]]                     the stage's sign-off line (name, date)
    <!-- signoff: Stage A -->    the same, labelled "Stage A done" (invisible on GitHub)
    ![fig:board-front](Caption)  a figure from the figs module
    ![Caption](figs/x.svg)       a figure from a file, relative to the .md;
                                 "half:" before the caption caps its height at half a page
    > **Stop:** text             a boxed note; the bold first word is its label
    [[pagebreak]]                a page break (also <!-- pagebreak -->)
    tables, ``` code ```, **bold**, *italic*, `code`, [links](url)

Everything is drawn to work printed in black and white: tick boxes are outlined
squares, notes are boxed and labelled in words, and no meaning rides on colour.
"""
import html
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True     # no __pycache__ beside the figure modules
HERE = os.path.dirname(os.path.abspath(__file__))
BOARDS = os.path.dirname(HERE)
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600'
         '&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:ital,wght@0,400;0,600;1,400&display=swap">')

# ------------------------------------------------------------------ inline


def inline(s):
    """Markdown inline subset to HTML. Code spans are protected first."""
    codes = []

    def keep(m):
        codes.append("<code>%s</code>" % html.escape(m.group(1)))
        return "\x00%d\x00" % (len(codes) - 1)

    s = re.sub(r"`([^`]+)`", keep, s)
    s = html.escape(s, quote=False)

    def blank(m):
        unit, _, expect = m.group(1).partition("|")
        unit, expect = unit.strip(), expect.strip()
        out = '<span class="blank%s"><span class="box"></span>' % ("" if unit or expect else " wide")
        if unit:
            out += '<span class="unit">%s</span>' % unit
        out += "</span>"
        if expect.lower() == "measure":
            out += '<span class="expect new">first board: record it</span>'
        elif expect:
            out += '<span class="expect">expect %s</span>' % expect
        return out

    s = re.sub(r"\[\[(?!sign\]\]|pagebreak\]\])([^\]]*)\]\]", blank, s)
    s = re.sub(r"\[ \]", '<span class="tick" aria-label="tick box"></span>', s)
    s = re.sub(r"\*\*\[verify([^\]]*)\]\*\*|\[verify([^\]]*)\]",
               lambda m: '<span class="tag">verify%s</span>' % (m.group(1) or m.group(2) or ""), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], s)
    return s


# ------------------------------------------------------------------- blocks

LIST_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def split_row(row):
    """Split a table row on '|', but not inside [[...]] blanks or `code`."""
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    cells, cur, depth, code, i = [], "", 0, False, 0
    while i < len(row):
        ch = row[i]
        if ch == "`":
            code = not code
        elif row.startswith("[[", i) and not code:
            depth += 1
            cur += "[["
            i += 2
            continue
        elif row.startswith("]]", i) and depth and not code:
            depth -= 1
            cur += "]]"
            i += 2
            continue
        elif ch == "|" and not depth and not code:
            cells.append(cur.strip())
            cur = ""
            i += 1
            continue
        cur += ch
        i += 1
    cells.append(cur.strip())
    return cells


class Doc:
    def __init__(self, figs, base):
        self.figs, self.fig_no, self.base = figs, 0, base
        self.stages = []          # (number or None, title, anchor)
        self.cover, self.body = [], []
        self.out = self.cover

    def figure(self, fid, caption):
        fn = self.figs.get(fid)
        if fn is None:
            return '<p class="missing">[missing figure %s]</p>' % html.escape(fid)
        self.fig_no += 1
        return ('<figure class="fig" id="fig-%s"><div class="pic">%s</div><figcaption><b>Figure %d.</b> %s'
                '</figcaption></figure>') % (fid, fn(), self.fig_no, inline(caption))

    def figure_file(self, src, caption):
        """A figure drawn to a file beforehand; src is relative to the markdown."""
        path = os.path.normpath(os.path.join(self.base, src))
        if not os.path.exists(path):
            return '<p class="missing">[missing figure %s]</p>' % html.escape(src)
        half = caption.startswith("half:")
        if half:
            caption = caption[5:].strip()
        self.fig_no += 1
        return ('<figure class="fig%s"><div class="pic"><img src="file://%s" alt=""></div><figcaption>'
                '<b>Figure %d.</b> %s</figcaption></figure>') % (
                    " half" if half else "", html.escape(path), self.fig_no, inline(caption))

    def table(self, rows):
        cells = [split_row(r) for r in rows]
        head, body = cells[0], [r for r in cells[2:]]
        out = ['<div class="tbl"><table><thead><tr>']
        out += ["<th>%s</th>" % inline(c) for c in head]
        out.append("</tr></thead><tbody>")
        for r in body:
            out.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
        out.append("</tbody></table></div>")
        return "".join(out)

    def lists(self, lines):
        """Nested lists from indented '-' or '1.' lines; '[ ]' after the marker makes a task."""
        items = []            # (indent, ordered, text)
        for ln in lines:
            m = LIST_RE.match(ln)
            if m:
                items.append([len(m.group(1).expandtabs(4)), m.group(2)[0].isdigit(), m.group(3),
                              int(m.group(2)[:-1]) if m.group(2)[0].isdigit() else 1])
            elif items:
                items[-1][2] += " " + ln.strip()
        # A nested list goes inside its parent's text span, not beside it: the li is a flex
        # row (tick, number, text), and a list after the span became a column of its own.
        out, stack = [], []   # stack of (indent, tag, counter)
        for indent, ordered, text, first in items:
            while stack and indent < stack[-1][0]:
                out.append("</span></li></%s>" % stack.pop()[1])
            if stack and indent == stack[-1][0]:
                out.append("</span></li>")
            if not stack or indent > stack[-1][0]:
                tag = "ol" if ordered else "ul"
                stack.append([indent, tag, first - 1])   # a list split by a code block resumes at its number
                out.append('<%s class="%s">' % (tag, "ol" if ordered else "ul"))
            stack[-1][2] += 1
            task = text.startswith("[ ] ")
            if task:
                text = text[4:]
            num = '<span class="n">%d.</span>' % stack[-1][2] if stack[-1][1] == "ol" else ""
            if task:
                out.append('<li class="task"><span class="tick"></span>%s<span class="t">%s'
                           % (num, inline(text)))
            else:
                out.append('<li>%s<span class="t">%s' % (num, inline(text)))
        while stack:
            out.append("</span></li></%s>" % stack.pop()[1])
        return "".join(out)

    def note(self, lines):
        text = " ".join(l.lstrip("> ").strip() for l in lines)
        m = re.match(r"\*\*([^*]+?):?\*\*:?\s*(.*)$", text)
        label, body = (m.group(1).rstrip(":"), m.group(2)) if m else ("Note", text)
        kind = "stop" if label.lower() in ("stop", "danger", "warning", "don't") else "note"
        return '<aside class="note %s"><span class="lbl">%s</span> %s</aside>' % (
            kind, html.escape(label), inline(body))

    def heading(self, level, text):
        if level == 1:
            self.out.append('<h1>%s</h1>' % inline(text))
            return
        if level == 2:
            self.out = self.body
            m = re.match(r"(\d+)\.\s+(.*)$", text)
            num, title = (m.group(1), m.group(2)) if m else (None, text)
            anchor = "s%d" % (len(self.stages) + 1)
            self.stages.append((num, title, anchor))
            # a title that names its own stages ("Stage A: power") would read "Stage 3 / Stage A"
            word = "Section" if re.match(r"Stages?\b", title) else "Stage"
            eyebrow = "%s %s" % (word, num) if num is not None else "Reference"
            self.out.append('<section class="stage" id="%s"><h2><span class="eyebrow">%s</span>'
                            '<span class="title">%s</span></h2>' % (anchor, eyebrow, inline(title)))
            return
        self.out.append("<h%d>%s</h%d>" % (level, inline(text), level))

    def signoff(self, label=None):
        num, title, _ = self.stages[-1] if self.stages else (None, "", "")
        what = "%s done" % inline(label) if label else "Stage %s done" % num if num else "Done"
        self.out.append('<div class="signoff"><span class="tick"></span><b>%s</b>'
                        '<span class="field">by<span class="line"></span></span>'
                        '<span class="field">date<span class="line short"></span></span>'
                        '<span class="field">board<span class="line short"></span></span></div>' % what)

    def parse(self, md):
        lines = md.splitlines()
        i, n = 0, len(lines)
        while i < n:
            ln = lines[i]
            st = ln.strip()
            if not st:
                i += 1
                continue
            if st.startswith("```"):
                j = i + 1
                while j < n and not lines[j].strip().startswith("```"):
                    j += 1
                code = "\n".join(lines[i + 1:j])
                self.out.append('<pre><code>%s</code></pre>' % html.escape(code))
                i = j + 1
                continue
            m = re.match(r"^(#{1,4})\s+(.*)$", st)
            if m:
                self.heading(len(m.group(1)), m.group(2))
                i += 1
                continue
            m = re.match(r"^!\[fig:([\w-]+)\]\((.*)\)$", st)
            if m:
                self.out.append(self.figure(m.group(1), m.group(2)))
                i += 1
                continue
            m = re.match(r"^!\[(.*)\]\(([^)\s]+)\)$", st)
            if m:
                self.out.append(self.figure_file(m.group(2), m.group(1)))
                i += 1
                continue
            if st.startswith("<!--"):
                j = i
                while j < n and "-->" not in lines[j]:
                    j += 1
                comment = " ".join(l.strip() for l in lines[i:j + 1])
                m = re.match(r"<!--\s*signoff:\s*(.*?)\s*-->$", comment)
                if m:
                    self.signoff(m.group(1))
                elif re.match(r"<!--\s*pagebreak\s*-->$", comment):
                    self.out.append('<div class="pb"></div>')
                i = j + 1             # any other comment prints nothing, as on GitHub
                continue
            if st == "[[sign]]":
                self.signoff()
                i += 1
                continue
            if st == "[[pagebreak]]":
                self.out.append('<div class="pb"></div>')
                i += 1
                continue
            if st.startswith("|"):
                j = i
                while j < n and lines[j].strip().startswith("|"):
                    j += 1
                self.out.append(self.table(lines[i:j]))
                i = j
                continue
            if st.startswith(">"):
                j = i
                while j < n and lines[j].strip().startswith(">"):
                    j += 1
                self.out.append(self.note(lines[i:j]))
                i = j
                continue
            if LIST_RE.match(ln):
                j = i
                while j < n and lines[j].strip() and (LIST_RE.match(lines[j]) or lines[j].startswith("  ")):
                    j += 1
                self.out.append(self.lists(lines[i:j]))
                i = j
                continue
            j = i
            while j < n and lines[j].strip() and not re.match(r"^(#|\||>|```|!\[|\[\[|<!--)", lines[j].strip()) \
                    and not LIST_RE.match(lines[j]):
                j += 1
            self.out.append("<p>%s</p>" % inline(" ".join(l.strip() for l in lines[i:j])))
            i = j


# -------------------------------------------------------------------- page

CSS = r"""
@page { size: A4; margin: 15mm 14mm 16mm;
  @top-left { content: "%(running)s"; font: 7.5pt "IBM Plex Sans", Helvetica, sans-serif; color: #444; }
  @top-right { content: "tick each box as it is done"; font: italic 7.5pt "IBM Plex Sans", Helvetica, sans-serif; color: #444; }
  @bottom-left { content: "%(source)s"; font: 7pt "IBM Plex Mono", Menlo, monospace; color: #444; }
  @bottom-right { content: "page " counter(page) " of " counter(pages); font: 600 8pt "IBM Plex Mono", Menlo, monospace; color: #000; } }
@page :first { @top-left { content: none; } @top-right { content: none; } }
:root { --ink: #111; --muted: #444; --rule: #888; --soft: #f1f1f1;
  --display: "Fraunces", Georgia, serif; --body: "IBM Plex Sans", Helvetica, Arial, sans-serif;
  --mono: "IBM Plex Mono", Menlo, monospace; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; color: var(--ink); background: #fff; font: 9.4pt/1.42 var(--body); }
h1, h2, h3 { font-family: var(--display); font-weight: 600; line-height: 1.15; }
h1 { font-size: 30pt; margin: 4mm 0 3mm; }
h2 { margin: 0 0 4mm; padding-bottom: 2mm; border-bottom: 2pt solid #000; break-after: avoid; }
h2 .eyebrow { display: block; font: 600 9pt var(--mono); letter-spacing: 0.12em; text-transform: uppercase; }
h2 .title { display: block; font-size: 20pt; margin-top: 1mm; }
h3 { font-size: 12.5pt; margin: 5mm 0 1.5mm; break-after: avoid; border-bottom: 0.6pt solid var(--rule); padding-bottom: 0.8mm; }
h4 { font: 600 9pt var(--body); margin: 3mm 0 1mm; break-after: avoid; }
p { margin: 1.4mm 0 2mm; orphans: 3; widows: 3; }
a { color: inherit; text-decoration: underline; text-decoration-thickness: 0.4pt; }
code { font: 0.9em var(--mono); background: var(--soft); border: 0.4pt solid #ccc; padding: 0 0.6mm; border-radius: 0.6mm; }
pre { font: 7.6pt/1.35 var(--mono); background: #fff; border: 0.6pt solid #000; padding: 2mm 3mm; white-space: pre-wrap;
  break-inside: auto; }
pre code { background: none; border: 0; padding: 0; font: inherit; }
section.stage { break-before: page; }
.cover-wrap { break-after: page; }
.cover-wrap .lead { font-size: 10.5pt; max-width: 165mm; }
.cover-wrap .meta { font: 8pt var(--mono); color: var(--muted); }
ul.ul, ol.ol { margin: 1mm 0 2mm; padding-left: 5mm; }
ol.ol { list-style: none; padding-left: 0; }
ol.ol > li { display: flex; gap: 1.6mm; }
ol.ol > li .n { font-weight: 600; min-width: 4.5mm; text-align: right; }
li { margin: 0.8mm 0; break-inside: avoid; }
li .t { flex: 1; min-width: 0; }
li .t > ul, li .t > ol { margin: 0.5mm 0 0; }
li.task { list-style: none; display: flex; gap: 2mm; align-items: flex-start; margin-left: -5mm; }
ol.ol > li.task { margin-left: 0; }
li.task > .tick { margin-top: 0.3mm; }
li.task .t > ul, li.task .t > ol { margin-top: 0.5mm; }
.tick { display: inline-block; flex: none; width: 3.6mm; height: 3.6mm; border: 0.9pt solid #000; border-radius: 0.4mm;
  background: #fff; vertical-align: -0.7mm; }
td .tick { margin: 0 auto; display: block; }
.blank { display: inline-flex; align-items: flex-end; gap: 0.8mm; margin: 0 0.6mm; white-space: nowrap; vertical-align: -1.2mm; }
.blank .box { display: inline-block; width: 17mm; height: 5.2mm; border: 0.8pt solid #000; border-radius: 0.5mm; background: #fff; }
.blank .unit { font: 600 8pt var(--mono); }
.expect { font: italic 7.8pt var(--body); color: var(--muted); margin: 0 1.2mm 0 0.6mm; white-space: nowrap; }
.expect::before { content: "("; } .expect::after { content: ")"; }
.expect.new { font-style: italic; border: 0.7pt dashed #000; border-radius: 0.5mm; padding: 0 1mm; }
.expect.new::before, .expect.new::after { content: none; }
.blank.wide .box { width: 50mm; }
td .blank.wide .box { width: 28mm; }
.tag { font: 600 6.8pt var(--mono); letter-spacing: 0.06em; text-transform: uppercase; border: 0.7pt dashed #000;
  padding: 0 0.8mm; border-radius: 0.5mm; white-space: nowrap; }
.tag::before { content: "\2610\00a0"; }
.tbl { margin: 1.5mm 0 3mm; }
table { border-collapse: collapse; width: 100%; font-size: 8.4pt; font-variant-numeric: tabular-nums; }
thead { display: table-header-group; }
th, td { border: 0.5pt solid #777; padding: 0.9mm 1.6mm; text-align: left; vertical-align: top; }
th { background: #e6e6e6; font: 600 7.4pt var(--body); text-transform: uppercase; letter-spacing: 0.05em; }
tr { break-inside: avoid; }
aside.note { display: block; border: 0.9pt solid #000; padding: 1.6mm 2.4mm; margin: 2mm 0 3mm; break-inside: avoid; font-size: 9pt; }
aside.note .lbl { font: 600 7.4pt var(--mono); text-transform: uppercase; letter-spacing: 0.08em; border: 0.8pt solid #000;
  padding: 0 1mm; margin-right: 1mm; }
aside.note.stop { border-width: 2pt; border-style: double; border-width: 3pt; }
aside.note.stop .lbl { background: #000; color: #fff; }
.signoff { display: flex; align-items: flex-end; gap: 4mm; border: 1.2pt solid #000; padding: 2.4mm 3mm; margin: 5mm 0 2mm;
  break-inside: avoid; font-size: 9.4pt; }
.signoff .field { display: inline-flex; align-items: flex-end; gap: 1.2mm; font-size: 8pt; color: var(--muted); }
.signoff .line { display: inline-block; width: 42mm; border-bottom: 0.8pt solid #000; height: 4mm; }
.signoff .line.short { width: 22mm; }
figure.fig { margin: 2mm 0 4mm; break-inside: avoid; text-align: center; }
figure.fig .pic svg { max-width: 100%; height: auto; }
figure.fig .pic img { max-width: 100%; max-height: 205mm; }
figure.fig.half .pic img { max-height: 110mm; }
figcaption { font-size: 8.2pt; text-align: left; margin-top: 1.2mm; color: var(--muted); }
figcaption b { color: var(--ink); }
.pb { break-after: page; }
.progress td:first-child { width: 14mm; }
.progress td:nth-child(3), .progress td:nth-child(4) { width: 30mm; }
.progress td { height: 7.5mm; vertical-align: middle; }
.missing { border: 1pt dashed #000; padding: 2mm; }
td:empty { height: 7mm; }
"""


def load_figs(name):
    path = os.path.join(HERE, name.replace("-", "_") + "_figs.py")
    if not os.path.exists(path):
        return {}
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_figs", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, HERE)
    spec.loader.exec_module(mod)
    return mod.FIGS


def build_html(name):
    src = os.path.join(BOARDS, name + ".md")
    md = open(src, encoding="utf-8").read()
    doc = Doc(load_figs(name), os.path.dirname(src))
    doc.parse(md)
    title = re.search(r"^#\s+(.*)$", md, re.M).group(1)
    stamp = time.strftime("%Y-%m-%d")
    css = CSS.replace("%(running)s", title.replace('"', "'")).replace(
        "%(source)s", "built %s from hardware/boards/%s.md" % (stamp, name))
    rows = []
    for num, stitle, anchor in doc.stages:
        if num is None:
            continue
        rows.append('<tr><td>%s</td><td><a href="#%s">%s</a></td><td><span class="tick"></span></td><td></td></tr>'
                    % (num, anchor, inline(stitle)))
    progress = ('<h3>Progress</h3><div class="tbl progress"><table><thead><tr><th>Stage</th><th>What</th>'
                '<th>Done</th><th>Date</th></tr></thead><tbody>%s</tbody></table></div>' % "".join(rows))
    body = "".join(doc.cover)
    body = '<div class="cover-wrap">%s%s</div>' % (body, progress)
    # close each stage section where the next begins
    parts = "".join(doc.body).split('<section class="stage"')
    stages = parts[0] + "".join('</section><section class="stage"' + p if k else '<section class="stage"' + p
                                for k, p in enumerate(parts[1:])) + ("</section>" if len(parts) > 1 else "")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>%s</title>%s<style>%s</style>'
            '</head><body>%s%s</body></html>') % (html.escape(title), FONTS, css, body, stages)


def to_pdf(html_path, pdf_path):
    if not os.path.exists(CHROME):
        sys.exit("build: no Chrome at %s (set CHROME=...)" % CHROME)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--run-all-compositor-stages-before-draw", "--generate-pdf-document-outline",
                    "--allow-file-access-from-files", "--virtual-time-budget=15000",
                    "--print-to-pdf=" + pdf_path, "file://" + html_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# Every guide this builds. coordinator_figs.py writes that guide's figure files; run it first
# after a layout change (--all does).
GUIDES = ["board-a-bringup", "board-b-bringup", "coordinator-bringup"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--all" in sys.argv:
        subprocess.run([sys.executable, os.path.join(HERE, "coordinator_figs.py")], check=True)
        args = GUIDES
    if not args:
        sys.exit(__doc__)
    for name in args:
        build(name.removesuffix(".md").split("/")[-1])


def build(name):
    out_dir = tempfile.mkdtemp(prefix="guide-")
    html_path = os.path.join(out_dir, name + ".html")
    open(html_path, "w", encoding="utf-8").write(build_html(name))
    pdf = os.path.join(BOARDS, name + ".pdf")
    to_pdf(html_path, pdf)
    print("build: %s" % os.path.relpath(pdf))
    if "--html" in sys.argv:
        print("build: html at %s" % html_path)
    if "--gray" in sys.argv:
        # A greyscale copy of every page, to check the guide still reads in black and white.
        prefix = os.path.join(out_dir, "gray")
        subprocess.run(["pdftoppm", "-gray", "-r", "70", "-png", pdf, prefix], check=True)
        print("build: greyscale pages in %s" % out_dir)


if __name__ == "__main__":
    main()
