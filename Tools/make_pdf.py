"""Turn a Markdown report into a polished PDF (for the report and meeting agents).

Usage:  ./pa make_pdf "<report.md>" [--title "..."] [--client "..."] [--kind "Portfolio Review"]
Writes  <report>.pdf next to the .md (the .md stays as the editable draft).

- The first "# Heading" is the title unless --title is given.
- Any section whose heading starts with "Check before" (internal notes for the adviser) is
  REMOVED from the PDF automatically. It stays in the .md.
- Printed with Google Chrome or Microsoft Edge (headless), so no extra software is needed.
- Every page gets a footer: who it is for / by, the date, and "Page 2 of 4". Headings stay with the text after them;
  table rows, cards and quotes don't split across pages (1.6.0).
- Visual building blocks for client reports (tiles, bars, cards, journey, timeline, steps): CSS classes "v-*",
  how and when to use them in Guides/visual-reports.md. Check the pages with `./pa pdf_pages "<pdf>"`.
"""
import sys, os, re, html, subprocess, tempfile, datetime, shutil, time
import markdown

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C
ADVISER = C.ME.get("full_name") or "your adviser"


def browser():
    """Chrome or Edge, used headless to print the PDF."""
    for b in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")):
        if os.path.exists(b):
            return b
    sys.exit("No Chrome or Edge found to make the PDF. Install Google Chrome (Windows PCs normally have Edge).")

DISCLAIMER = ("This document is for discussion purposes and is based on the information available at the date shown. "
              "It does not constitute an offer or a recommendation. Non-guaranteed values and past performance are not "
              "indicative of future results. Any recommendation is subject to a full needs analysis.")

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #1d2433; font-size: 10.5pt; line-height: 1.5; }
.cover { border-bottom: 3px solid #1f4e78; padding-bottom: 10px; margin-bottom: 18px; }
.kind { color: #1f4e78; font-size: 9pt; letter-spacing: .12em; text-transform: uppercase; font-weight: 600; }
.cover h1 { font-size: 22pt; margin: 4px 0 6px; color: #10243b; }
.meta { color: #5a6475; font-size: 9.5pt; }
h1 { font-size: 16pt; color: #10243b; }
h2 { font-size: 13pt; color: #1f4e78; border-bottom: 1px solid #d8dee8; padding-bottom: 3px; margin-top: 20px; }
h3 { font-size: 11pt; color: #10243b; margin-bottom: 4px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.5pt; page-break-inside: avoid; }
th { background: #1f4e78; color: #fff; text-align: left; padding: 6px 7px; font-weight: 600; }
td { border-bottom: 1px solid #e3e7ee; padding: 5px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #f6f8fb; }
blockquote { border-left: 3px solid #1f4e78; margin: 8px 0; padding: 4px 12px; background: #f3f6fa; color: #33405a; }
ul, ol { padding-left: 20px; } li { margin: 2px 0; }
h1, h2, h3, h4 { break-after: avoid; }
tr, blockquote, li, .tile, .card, .step, .row { break-inside: avoid; }
p { orphans: 3; widows: 3; }
.foot { margin-top: 26px; border-top: 1px solid #d8dee8; padding-top: 8px; color: #6b7487; font-size: 8pt; }
"""


# Visual building blocks for client reports (1.6.0): for the one-page summary AND for journey / multi-page
# sections. How and when to use each: Guides/visual-reports.md (HTML snippets there). All classes start with "v-"
# so they never clash with a report's own <style>. Colours: navy = guaranteed / what you have, amber = not
# guaranteed / attention, green = fine, grey = not built for it / empty.
VISUAL = """
:root { --v-navy: #1f4e78; --v-ink: #10243b; --v-amber: #d9821c; --v-green: #2f7d52; --v-red: #b8452f;
        --v-muted: #5a6475; --v-line: #dde3ec; --v-soft: #f4f6f9; }
.v-lead { font-size: 11.8pt; line-height: 1.33; color: var(--v-ink); margin: 0 0 9px; font-weight: 500; }
.v-lead b { font-weight: 650; }
.v-h { font-family: 'Segoe UI Variable Display', 'Segoe UI', Arial, sans-serif; font-size: 10.8pt; font-weight: 650;
       color: var(--v-navy); margin: 11px 0 5px; break-after: avoid; }
.v-note { font-size: 8.6pt; color: var(--v-muted); margin: 3px 0 0; line-height: 1.35; }
.v-fine { font-size: 7.6pt; color: #7a8394; margin-top: 6px; line-height: 1.35; }
.v-key { font-size: 8pt; color: var(--v-muted); margin-top: 4px; }
.v-key i { display: inline-block; width: 9px; height: 9px; border-radius: 2px; vertical-align: -1px; margin: 0 3px 0 9px; }
.v-key i:first-child { margin-left: 0; }
.v-g { background: var(--v-navy); } .v-n { background: var(--v-amber); } .v-ok { background: var(--v-green); }
.v-e { background: #e9edf2; }
/* split bar: one sum divided into parts (widths in % add up to 100) */
.v-split { display: flex; height: 30px; border-radius: 6px; overflow: hidden; font-size: 9.2pt; font-weight: 600;
           color: #fff; break-inside: avoid; }
.v-split > div { display: flex; align-items: center; padding: 0 10px; white-space: nowrap; overflow: hidden; }
.v-split .v-p2 { background: #7a8aa0; } .v-split .v-p1 { background: var(--v-navy); } .v-split .v-p3 { background: var(--v-amber); }
.v-splitlbl { display: flex; font-size: 8.4pt; color: var(--v-muted); margin-top: 3px; }
/* bar rows: label | bar | amount. Bars in one block share one scale; say so in the key */
.v-bars { break-inside: avoid; }
.v-row { display: flex; align-items: center; gap: 10px; margin: 4px 0; font-size: 9pt; }
.v-row .v-l { flex: none; width: 190px; color: var(--v-ink); line-height: 1.25; }
.v-row .v-bar { flex: 1; }
.v-row .v-amt { flex: none; width: 110px; text-align: left; font-weight: 600; color: var(--v-ink);
                font-variant-numeric: tabular-nums; }
.v-bar { display: flex; height: 12px; border-radius: 3px; overflow: hidden; background: #e9edf2; }
.v-bar > span { display: block; height: 100%; }
/* have vs need: filled = what they have, the tick mark = what the goal needs */
.v-gap { position: relative; }
.v-gap .v-need { position: absolute; top: -3px; bottom: -3px; width: 2px; background: var(--v-ink); }
/* big-number tiles */
.v-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 7px; margin: 4px 0 6px; }
.v-tile { border: 1px solid var(--v-line); border-radius: 7px; padding: 7px 9px; break-inside: avoid; }
.v-tile .v-big { font-size: 15pt; font-weight: 650; color: var(--v-ink); line-height: 1.1; font-variant-numeric: tabular-nums; }
.v-tile .v-lb { font-size: 8.3pt; color: var(--v-muted); line-height: 1.3; margin-top: 2px; }
.v-tile.v-good { background: #eef7f1; border-color: #b7dcc6; } .v-tile.v-warn { background: #fff6ec; border-color: #f0c48a; }
/* option cards (2 to 4 side by side) */
.v-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 7px; }
.v-card { border: 1px solid var(--v-line); border-top: 3px solid var(--v-navy); border-radius: 6px; padding: 7px 8px 8px;
          break-inside: avoid; }
.v-card.v-on { border-top-color: var(--v-amber); background: #fffaf3; }
.v-card .v-nm { font-weight: 650; color: var(--v-ink); font-size: 9.4pt; line-height: 1.2; display: flex; gap: 6px; }
.v-num { flex: none; width: 16px; height: 16px; border-radius: 50%; background: var(--v-navy); color: #fff; font-size: 8pt;
         font-weight: 650; display: inline-flex; align-items: center; justify-content: center; margin-top: 1px; }
.v-card .v-bf { font-size: 8.4pt; color: var(--v-navy); font-weight: 600; margin: 3px 0 6px; line-height: 1.25; }
.v-card dl { margin: 0; font-size: 8.2pt; line-height: 1.3; }
.v-card dt { color: var(--v-muted); margin-top: 2px; } .v-card dd { margin: 0; color: var(--v-ink); font-weight: 500; }
.v-card .v-val { font-size: 12pt; font-weight: 650; color: var(--v-ink); margin-top: 6px; font-variant-numeric: tabular-nums; }
.v-card .v-bar { margin: 4px 0 2px; }
/* fit grid: ●● strong, ● helps, – not built for it */
table.v-fit { width: 100%; border-collapse: collapse; font-size: 8.8pt; margin: 2px 0 0; }
table.v-fit th { background: none; color: var(--v-muted); font-weight: 600; font-size: 8.2pt; border-bottom: 1px solid var(--v-line);
                 padding: 3px 6px; text-align: center; }
table.v-fit td { padding: 2px 6px; border-bottom: 1px solid #eef1f5; text-align: center; background: none !important;
                 letter-spacing: .12em; color: var(--v-navy); font-size: 10pt; }
table.v-fit th:first-child, table.v-fit td:first-child { text-align: left; letter-spacing: 0; color: var(--v-ink); font-size: 8.8pt; }
table.v-fit td.v-no { color: #b8c0cc; }
/* journey: horizontal track of stages/dates with ages; .v-here = you are here, .v-key-pt = a key date */
.v-journey { display: flex; position: relative; margin: 8px 0 4px; break-inside: avoid; }
.v-journey:before { content: ""; position: absolute; left: 8px; right: 8px; top: 7px; height: 2px; background: var(--v-line); }
.v-journey > div { flex: 1; position: relative; padding: 20px 5px 0 0; font-size: 8.2pt; color: #33405a; line-height: 1.28; }
.v-journey > div:before { content: ""; position: absolute; left: 1px; top: 1px; width: 14px; height: 14px; border-radius: 50%;
                          background: #fff; border: 3px solid var(--v-navy); box-sizing: border-box; }
.v-journey > div.v-here:before { background: var(--v-amber); border-color: var(--v-amber); }
.v-journey > div.v-key-pt:before { background: var(--v-navy); }
.v-journey b { display: block; color: var(--v-ink); font-size: 9pt; }
.v-journey .v-age { display: block; color: var(--v-muted); font-size: 7.8pt; margin-bottom: 2px; }
/* lanes: one strip per plan over the years. Top half grey = you pay in; bottom half teal = it pays you;
   .v-mark navy line = capital 100% guaranteed from here; .v-mark.v-n amber line = an illustrated milestone.
   left/width are % of the time axis (same axis for every lane; label it with .v-axis) */
.v-lanes { break-inside: avoid; margin: 4px 0; }
.v-lane { display: flex; align-items: center; gap: 10px; margin: 7px 0; font-size: 8.6pt; }
.v-lane .v-l { flex: none; width: 150px; color: var(--v-ink); font-weight: 600; line-height: 1.2; }
.v-lane .v-l small { display: block; font-weight: 400; color: var(--v-muted); font-size: 7.6pt; }
.v-lane .v-track { flex: 1; position: relative; height: 18px; background: var(--v-soft); border-radius: 3px; }
.v-track > span { position: absolute; height: 7px; border-radius: 2px; }
.v-track > span.v-pay { top: 1px; background: #9aa7b8; }
.v-track > span.v-get { bottom: 1px; background: #2a7f8f; }
.v-track > span.v-mark { top: -4px; bottom: -4px; height: auto; width: 3px; border-radius: 1px; background: var(--v-navy); }
.v-track > span.v-mark.v-n { background: var(--v-amber); }
.v-axis { position: relative; height: 13px; margin: 2px 0 0 160px; font-size: 7.6pt; color: var(--v-muted); }
.v-axis span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
.v-key i.v-pay { background: #9aa7b8; } .v-key i.v-get { background: #2a7f8f; }
.v-key i.v-markk { width: 3px; background: var(--v-navy); } .v-key i.v-markn { width: 3px; background: var(--v-amber); }
/* vertical timeline, numbered steps, status chips, two columns */
ul.v-tl { list-style: none; padding: 0; margin: 0 0 0 5px; font-size: 8.8pt; border-left: 2px solid var(--v-line); }
ul.v-tl li { position: relative; padding: 0 0 5px 13px; margin: 0; line-height: 1.3; max-width: none; }
ul.v-tl li:before { content: ""; position: absolute; left: -6px; top: 3px; width: 9px; height: 9px; border-radius: 50%;
                    background: #fff; border: 2px solid var(--v-navy); box-sizing: border-box; }
ul.v-tl li.v-here:before { background: var(--v-amber); border-color: var(--v-amber); }
ol.v-steps { counter-reset: s; list-style: none; padding: 0; margin: 0; font-size: 8.9pt; }
ol.v-steps li { counter-increment: s; position: relative; padding: 0 0 6px 26px; line-height: 1.32; max-width: none; }
ol.v-steps li:before { content: counter(s); position: absolute; left: 0; top: 0; width: 18px; height: 18px; border-radius: 50%;
                       background: var(--v-navy); color: #fff; font-size: 8.5pt; font-weight: 650; display: flex;
                       align-items: center; justify-content: center; }
.v-chip { display: inline-block; font-size: 7.8pt; font-weight: 600; padding: 1px 7px; border-radius: 9px; vertical-align: 1px; }
.v-chip.v-fine-c { background: #e3f1e8; color: var(--v-green); } .v-chip.v-look { background: #fdf0de; color: #9a5b0e; }
.v-chip.v-act { background: #f8e3de; color: var(--v-red); }
.v-two { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.v-page { break-before: page; }
"""


def page_css(left, font="'Segoe UI', Arial, sans-serif"):
    """Footer on every page: who/date on the left, page numbers on the right."""
    left = left.replace("\\", "").replace('"', "'")
    box = f"font-family: {font}; font-size: 7.5pt; color: #8a93a3;"
    return (f'@page {{ @bottom-left {{ content: "{left}"; {box} }}'
            f' @bottom-right {{ content: "Page " counter(page) " of " counter(pages); {box} }} }}')


def strip_internal(md_text):
    out, skip, level = [], False, 0
    for line in md_text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            lv = len(m.group(1))
            if re.match(r"(\*\*)?\s*\d*\.?\s*check before", m.group(2), re.I):
                skip, level = True, lv; continue
            if skip and lv <= level:
                skip = False
        if not skip:
            out.append(line)
    return "\n".join(out)


def _wait_for_pdf(path, limit=60):
    """True once the PDF exists, ends with %%EOF and its size has stopped changing."""
    last, t0 = -1, time.time()
    while time.time() - t0 < limit:
        if os.path.exists(path):
            size = os.path.getsize(path)
            if size > 0 and size == last:
                with open(path, "rb") as f:
                    f.seek(max(0, size - 64)); tail = f.read()
                if b"%%EOF" in tail: return True
            last = size
        time.sleep(0.5)
    return False


def main():
    a = sys.argv[1:]
    opts = {}
    for k in ("--title", "--client", "--kind"):
        if k in a:
            i = a.index(k); opts[k] = a[i + 1]; del a[i:i + 2]
    if len(a) != 1: sys.exit(__doc__)
    src = a[0]
    text = strip_internal(open(src, encoding="utf-8").read())
    title = opts.get("--title")
    m = re.search(r"^#\s+(.+)$", text, re.M)
    if not title and m: title = m.group(1).strip()
    if m: text = text.replace(m.group(0), "", 1)
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    meta = " · ".join(x for x in (
        f"Prepared for {html.escape(opts['--client'])}" if opts.get("--client") else "",
        f"Prepared by {ADVISER}", datetime.date.today().strftime("%d %B %Y")) if x)
    foot_left = " · ".join(x for x in (f"For {opts['--client']}" if opts.get("--client") else "",
                                        ADVISER, datetime.date.today().strftime("%d %b %Y")) if x)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{CSS}{VISUAL}{page_css(foot_left)}</style></head><body>
<div class="cover"><div class="kind">{html.escape(opts.get('--kind', 'Report'))}</div>
<h1>{html.escape(title or 'Report')}</h1><div class="meta">{meta}</div></div>
{body}
<div class="foot">{DISCLAIMER}</div></body></html>"""
    out = os.path.splitext(os.path.abspath(src))[0] + ".pdf"
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page); tmp = f.name
    # 1.6.0: on Windows msedge.exe can hand the print job to a background Edge and return at once; the PDF appears
    # a second later (or a stray copy lands later). So the browser prints into a private temp folder with its own
    # throwaway profile, we wait up to 60 s for a finished PDF, and only that is moved next to the report.
    tmpdir = tempfile.gettempdir()
    for d in os.listdir(tmpdir):                      # our own leftovers older than 10 minutes
        full = os.path.join(tmpdir, d)
        if d.startswith("makepdf-") and os.path.isdir(full) and time.time() - os.path.getmtime(full) > 600:
            shutil.rmtree(full, ignore_errors=True)
    work = tempfile.mkdtemp(prefix="makepdf-")
    cand = os.path.join(work, "report.pdf")
    try:
        subprocess.run([browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
                        f"--user-data-dir={os.path.join(work, 'profile')}", f"--print-to-pdf={cand}",
                        "file://" + ("/" if os.name == "nt" else "") + tmp.replace("\\", "/")],
                       timeout=120, capture_output=True)
        ok = _wait_for_pdf(cand)
    finally:
        os.remove(tmp)
    if not ok: sys.exit("PDF was not created.")
    os.replace(cand, out)
    shutil.rmtree(work, ignore_errors=True)
    print(out)


if __name__ == "__main__":
    main()
