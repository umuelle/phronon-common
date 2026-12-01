"""The fleet's PDF builder, run in real browsers (TO DO FL-098, 26 October 2026).

pdf-report.js is the machinery under three reports (Layoff, Whiteout, Polarity
Profiler). What it does can only be judged in a browser with jsPDF loaded:
which characters reach the PDF, where the cursor goes, when a page starts, what
is skipped rather than allowed to break the document. So this serves a page
under the strictest Content-Security-Policy in the fleet (Whiteout's: no
inline script, images from 'self' and data: only), builds a report with the
real master and the tools' own jsPDF, and checks what came out, in Chromium
and in WebKit.

What would go red:
  * a character outside what jsPDF's fonts can print reaching doc.text (it
    prints a wrong glyph and mismeasures the line), or a WinAnsi mark (a dash,
    a curly quote) being thrown away although the font has it;
  * a paragraph that runs past the bottom limit instead of starting a page;
  * a chart in a hidden tab coming out empty, or a broken chart, an empty
    canvas or a missing html2canvas costing the whole document;
  * a chart printing differently from how the chart engine saves it: since
    27 October 2026 (FL-098 point 1) the PDF's picture of a chart is
    PhrononCharts.chartPng's, pixel for pixel, in the font the page showed;
    and a page without the engine losing more than its charts;
  * a table cell cut to one line, or a table without a <thead> failing;
  * page numbers on the wrong pages; hidden panels left open afterwards;
  * a CSP violation, or output that is not a PDF.

jsPDF comes from a tool's static/vendor/ beside this package (the matrix and
the workspace always have one); without one the test skips and says so.
Needs Playwright: on this Mac the browser venv of
server-ops/browser_submit_check.py, re-run under it when pytest's interpreter
lacks it. Run directly for a readable report:
    ~/.local/phronon-browser/venv/bin/python tests/test_pdf_report_browser.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
BUILDER = PACKAGE / "pdf-report.js"
ENGINE = PACKAGE / "svg-charts.js"
# Whichever jsPDF the tools carry: the file name holds its version, and a
# test that named one version would skip without a word the day the tools
# move to the next.
JSPDF_GLOB = "jspdf-*.umd.min.js"
JSPDF_DIRS = [PACKAGE.parent / tool / "static" / "vendor"
              for tool in ("Whiteout", "Layoff-Exercise", "polarity-profiler")]
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; "
       "base-uri 'self'; frame-ancestors 'self'; form-action 'self'")

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>pdf probe</title></head>
<body>
  <div class="tab-panel" id="shown"><svg id="chart" viewBox="0 0 400 200">
    <rect x="0" y="0" width="400" height="200" fill="#ffffff"/>
    <rect x="20" y="20" width="300" height="60" fill="#2e78d2"/>
    <text x="20" y="150" font-size="20">Group A − 12</text></svg></div>
  <div class="tab-panel" id="away" hidden><svg id="hidden-chart" viewBox="0 0 300 300">
    <circle cx="150" cy="150" r="120" fill="#d14836"/></svg></div>
  <div class="tab-panel" id="styled" style="display:none"></div>
  <div id="fonted" style="font-family: monospace"><svg id="fonted-chart" viewBox="0 0 300 80">
    <rect x="0" y="0" width="300" height="80" fill="#ffffff"/>
    <text x="10" y="52" font-size="32">Mmm iii 123</text></svg></div>
  <table id="t">
    <thead><tr><th>Group</th><th>Score</th><th>Note</th></tr></thead>
    <tbody>
      <tr><td>A</td><td>−32</td><td>20 short of its best member, which the second round closed almost entirely, and the third round then opened again</td></tr>
      <tr><td>B ▲</td><td>▼ −5</td><td>✓ surfaced</td></tr>
    </tbody>
  </table>
  <table id="headless"><tbody><tr><td>x</td><td>y</td></tr></tbody></table>
  <table id="empty"><thead><tr><th>Nothing</th></tr></thead><tbody></tbody></table>
  <script src="/jspdf.js"></script>
  <script src="/svg-charts.js"></script>
  <script src="/pdf-report.js"></script>
  <script src="/probe.js"></script>
</body></html>
"""

PROBE_JS = r"""
'use strict';
window.__violations = [];
document.addEventListener('securitypolicyviolation', function (e) {
  window.__violations.push(e.violatedDirective + ' ' + e.blockedURI);
});
window.__probe = (async function () {
  var P = window.PhrononPdf, out = {};
  out.ready = P.ready();
  out.safe = P.safe('−32 ▲ 3, ▼ −5, ▲ +2 ≥ 70 ≤ 9 → ↔ ' +
                    '✓ ○ ⚠ risk Δ ─ “q” ‘s’ – — ' +
                    '… • € üß x 😀 中');

  // The panels: shown both ways a tool hides one, then put back.
  var restore = P.revealPanels('.tab-panel');
  out.revealed = [document.getElementById('away').hidden,
                  document.getElementById('styled').style.display];
  restore();
  out.restored = [document.getElementById('away').hidden,
                  document.getElementById('styled').style.display];

  // The PDF's picture of a chart is the chart engine's picture (FL-098
  // point 1): drawn in the font the page showed (monospace here; an image of
  // an SVG knows no page font, so a routine of its own prints serif).
  var fonted = document.getElementById('fonted-chart');
  var mine = await P.svgCanvas(fonted, 2);
  var png = await window.PhrononCharts.chartPng(fonted, { scale: 2, background: '#ffffff' });
  var bmp = await createImageBitmap(png);
  var ref = document.createElement('canvas');
  ref.width = bmp.width; ref.height = bmp.height;
  ref.getContext('2d').drawImage(bmp, 0, 0);
  var px = function (c) { return c.getContext('2d').getImageData(0, 0, c.width, c.height).data; };
  var a = px(mine.canvas), b = px(ref), differ = 0;
  if (a.length !== b.length) differ = -1;
  else for (var i = 0; i < a.length; i++) { if (Math.abs(a[i] - b[i]) > 8) differ++; }
  out.engineSame = { size: [mine.canvas.width, mine.canvas.height, ref.width, ref.height],
                     units: [mine.width, mine.height], differ: differ };

  var r = P.report({ orientation: 'portrait', margin: 14, bottom: 18 });
  out.page = [r.W, r.H, r.usable];
  // Every string doc.text is handed, to check none escaped safe().
  var seen = [];
  var realText = r.doc.text.bind(r.doc);
  r.doc.text = function (t) {
    (Array.isArray(t) ? t : [t]).forEach(function (s) { seen.push(String(s)); });
    return realText.apply(null, arguments);
  };

  out.textH = r.text('Polarity ↔ profile', 14, 20, { size: 10 });
  out.wrapH = r.text('one two three four five six seven eight nine ten', 14, 30,
                     { size: 10, maxW: 30 });

  r.y = 270;
  var long = new Array(40).join('A long sentence that keeps going. ');
  out.writeLines = r.write(long, { size: 9.5, lineH: 4.4, room: 6, after: 2 });
  out.afterWrite = { y: r.y, pages: r.doc.getNumberOfPages() };

  r.page();
  out.svgShown = await r.svg(document.getElementById('chart'), { after: 5 });
  out.yAfterSvg = r.y;
  out.svgHidden = await r.svg(document.getElementById('hidden-chart'), { w: 60 });
  out.yAfterHidden = r.y;
  var broken = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  out.svgBroken = await r.svg(broken);
  var blank = document.createElement('canvas');
  blank.width = 0; blank.height = 0;
  out.imageEmpty = r.image({ canvas: blank, width: 10, height: 10 });
  out.domWithoutLibrary = await r.dom(document.body);
  // A page that prints charts loads the engine; without it a chart is
  // skipped, and the report still comes out.
  var engine = window.PhrononCharts;
  window.PhrononCharts = undefined;
  out.svgWithoutEngine = await r.svg(fonted);
  window.PhrononCharts = engine;

  r.page();
  out.table = r.table(document.getElementById('t'));
  out.headless = r.table(document.getElementById('headless'));
  out.emptyTable = r.table(document.getElementById('empty'));

  var numbered = [];
  r.eachPage(function (doc, p, n) { numbered.push(p + '/' + n); }, { from: 2 });
  out.numbered = numbered;
  var allButLast = [];
  r.eachPage(function (doc, p) { allButLast.push(p); }, { from: 2, to: -1 });
  out.allButLast = allButLast;

  out.pages = r.doc.getNumberOfPages();
  out.seen = seen;
  var bytes = r.doc.output();
  out.head = bytes.slice(0, 5);

  // The fleet's page (1 December 2026): the frame, the cover's title block,
  // the two headings and the footer. What is written, on which page, where.
  var f = P.report({ frame: true, orientation: 'landscape', margin: 3 });
  out.frame = [f.W, f.H, f.margin, f.bottom, f.usable];
  var wrote = [];
  var fText = f.doc.text.bind(f.doc);
  f.doc.text = function (t, x, y) {
    (Array.isArray(t) ? t : [t]).forEach(function (line) {
      wrote.push([f.doc.getCurrentPageInfo().pageNumber, String(line), Math.round(x * 10) / 10, Math.round(y * 10) / 10]);
    });
    return fText.apply(null, arguments);
  };
  var artBox = null;
  await f.cover({ ground: [31, 58, 51], ink: [244, 239, 226], soft: [200, 205, 195],
                  art: function (box) { artBox = box; return Promise.reject(new Error('no picture')); },
                  tool: 'Peak Season', kind: 'Debrief', lines: ['Session BRW1 \u2192 six hotels', '', 'Six seasons'],
                  note: 'Group results only.', site: 'peak-season.org' });
  out.artBox = artBox;
  out.coverY = f.y;
  out.bareCover = (await P.report({ frame: true }).cover({ tool: 'Bare' })) ? true : false;
  f.page();
  var y0 = f.y;
  f.heading('The valley', { level: 1 });
  out.titleAdvance = f.y - y0;
  y0 = f.y;
  f.heading('What the guests wrote');
  out.headingAdvance = f.y - y0;
  f.y = f.H - f.bottom - 5;
  f.heading('A heading at the foot of a page');
  out.headingBroke = f.doc.getNumberOfPages();
  f.page();
  f.footer({ left: 'Peak Season  \u00b7  peak-season.org  \u00b7  part of Phronon', note: 'A reading aid.' });
  var plain = P.report({ frame: true });
  plain.page(); plain.page();
  var plainWrote = [];
  var pText = plain.doc.text.bind(plain.doc);
  plain.doc.text = function (t, x, y) {
    plainWrote.push([plain.doc.getCurrentPageInfo().pageNumber, String(t), Math.round(y * 10) / 10]);
    return pText.apply(null, arguments);
  };
  plain.footer({ left: 'Tool', to: -1 });
  out.plainFooter = plainWrote;
  out.wrote = wrote;
  out.framePages = f.doc.getNumberOfPages();
  out.violations = window.__violations;
  return out;
})().catch(function (e) { return { error: String(e && e.stack || e) }; });
"""


def _jspdf() -> Path | None:
    return next((p for d in JSPDF_DIRS for p in sorted(d.glob(JSPDF_GLOB))), None)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (http.server's name)
        files = {
            "/": (PAGE.encode(), "text/html; charset=utf-8"),
            "/jspdf.js": (_jspdf().read_bytes(), "text/javascript; charset=utf-8"),
            "/pdf-report.js": (BUILDER.read_bytes(), "text/javascript; charset=utf-8"),
            "/svg-charts.js": (ENGINE.read_bytes(), "text/javascript; charset=utf-8"),
            "/probe.js": (PROBE_JS.encode(), "text/javascript; charset=utf-8"),
        }
        body, ctype = files.get(self.path, (b"not found", "text/plain"))
        self.send_response(200 if self.path in files else 404)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def probe() -> dict:
    from playwright.sync_api import sync_playwright

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    report: dict = {}
    try:
        with sync_playwright() as p:
            for name in ("chromium", "webkit"):
                try:
                    browser = getattr(p, name).launch()
                except Exception:  # noqa: BLE001 - WebKit absent is reported, not fatal
                    continue
                try:
                    page = browser.new_page()
                    errors: list = []
                    page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                    page.goto(url)
                    res = page.evaluate("window.__probe")
                    res["pageErrors"] = errors
                    report[name] = res
                finally:
                    browser.close()
    finally:
        server.shutdown()
    return report


def _have_playwright() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def _report() -> dict:
    import pytest
    if _jspdf() is None:
        pytest.skip("no jsPDF beside the package (a tool's static/vendor/ is needed)")
    if _have_playwright():
        return probe()
    if not BROWSER_VENV_PY.exists():
        pytest.skip("playwright is not installed (browser venv: "
                    "server-ops/browser_submit_check.py has the two install lines)")
    run = subprocess.run([str(BROWSER_VENV_PY), __file__, "--json"],
                         capture_output=True, text=True, timeout=240,
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


# "▼ −5": the number carries its own sign, so the arrow is decoration and goes.
SAFE = ("-32 + 3, -5, +2 >= 70 <= 9 -> <-> • o ! risk Delta - “q” ‘s’ "
        "– — … • € üß x  ")
ALLOWED = set(chr(c) for c in range(0x100)) | set(
    "€‚ƒ„…†‡ˆ‰Š‹ŒŽ"
    "‘’“”•–—˜™š›œžŸ")


def _check(report: dict) -> None:
    assert "chromium" in report, report.keys()
    for key, r in report.items():
        assert "error" not in r, (key, r.get("error"))
        assert r["pageErrors"] == [] and r["violations"] == [], (key, r["pageErrors"], r["violations"])
        assert r["ready"] is True and r["head"] == "%PDF-", key

        # Characters: meaning kept as ASCII, WinAnsi marks kept, the rest gone.
        assert r["safe"] == SAFE, (key, r["safe"])
        bad = sorted({ch for s in r["seen"] for ch in s if ch not in ALLOWED})
        assert not bad, (key, "reached doc.text unfiltered", bad)
        assert "Polarity <-> profile" in r["seen"], key

        assert r["revealed"] == [False, "block"], key
        assert r["restored"] == [True, "none"], key

        assert r["page"] == [210, 297, 182], key
        assert abs(r["textH"] - 4.2) < 1e-9, key
        assert r["wrapH"] > 2 * 4.2, (key, "maxW did not wrap")

        # The paragraph started at 270 mm with 18 mm kept free: it went on to
        # page 2 and every line stayed above the limit.
        assert r["writeLines"] > 10 and r["afterWrite"]["pages"] >= 2, key
        assert r["afterWrite"]["y"] <= 297 - 18 + 4.4 + 2, key

        # Charts: the shown one across the usable width, the hidden-tab one at
        # its asked width; failures skipped, nothing thrown.
        assert r["svgShown"] is True and abs(r["yAfterSvg"] - (14 + 182 / 2 + 5)) < 1e-6, key
        assert r["svgHidden"] is True and abs(r["yAfterHidden"] - (r["yAfterSvg"] + 60)) < 1e-6, key
        assert r["svgBroken"] is False and r["imageEmpty"] is False, key
        assert r["domWithoutLibrary"] is False, key
        assert r["svgWithoutEngine"] is False, key

        # The chart's picture is the engine's, pixel for pixel, at the asked
        # scale, with the SVG's own units for the proportions.
        same = r["engineSame"]
        assert same["size"] == [600, 160, 600, 160] and same["units"] == [300, 80], (key, same)
        assert same["differ"] == 0, (key, "the PDF draws charts unlike the engine", same)

        # Tables: the long cell wrapped to two lines and cut with '..'; the
        # arrows made safe; a table without <thead> laid out; an empty one skipped.
        assert r["table"] is True and r["headless"] is True and r["emptyTable"] is False, key
        cells = [s for s in r["seen"] if s.startswith("20 short") or s.endswith("..")]
        assert cells and any(s.endswith("..") for s in cells), (key, cells)
        assert "-32" in r["seen"] and "-5" in r["seen"], (key, r["seen"][-12:])
        assert any(s.startswith("B +") for s in r["seen"]), (key, r["seen"][-12:])

        n = r["pages"]
        assert r["numbered"] == [f"{p}/{n}" for p in range(2, n + 1)], key
        assert r["allButLast"] == list(range(2, n)), key

        # The fleet's page: portrait with 16 mm round and 18 mm for the footer,
        # whatever else the caller asked for.
        assert r["frame"] == [210, 297, 16, 18, 178], (key, r["frame"])
        wrote = r["wrote"]
        cover = {text: (x, y) for page, text, x, y in wrote if page == 1}
        # The cover: the tool's picture gets the same box in every report, and
        # one that fails costs the picture only. The title block stands at the
        # same places; an empty line is left out; the arrow is made safe.
        assert r["artBox"] == {"x": 16, "y": 30, "w": 178, "h": 96}, (key, r["artBox"])
        assert cover["Peak Season"] == (16, 150) and cover["Debrief"] == (16, 161), (key, cover)
        assert cover["Session BRW1 -> six hotels"] == (16, 179), (key, cover)
        assert cover["Six seasons"][1] > 179 and "" not in cover, (key, cover)
        assert cover["Group results only."] == (16, 270), (key, cover)
        assert cover["peak-season.org  ·  part of Phronon  ·  phronon.org"] == (16, 278), (key, cover)
        assert r["coverY"] == 16 and r["bareCover"] is True, key
        # Headings: a title is taller than a heading with its rule, and a
        # heading that no longer fits starts a page.
        assert r["titleAdvance"] == 12.5 and r["headingAdvance"] == 7, (key, r["titleAdvance"], r["headingAdvance"])
        assert r["headingBroke"] == 3, (key, r["headingBroke"])
        # The footer: on every page but the cover, the note above the tool's
        # line, the page as "3 / 4" at the right margin.
        n = r["framePages"]
        assert n == 4, (key, n)
        for page in range(2, n + 1):
            foot = {text: (x, y) for pg, text, x, y in wrote if pg == page and y > 297 - 18}
            assert foot.get("A reading aid.") == (16, 288), (key, page, foot)
            assert foot.get("Peak Season  ·  peak-season.org  ·  part of Phronon") == (16, 291.5), (key, page, foot)
            assert foot.get(f"{page} / {n}") == (194, 291.5), (key, page, foot)
        assert not [w for w in wrote if w[0] == 1 and " / " in w[1]], (key, "the cover is numbered")
        # Without a note the line sits a little higher, and `to: -1` leaves a
        # back cover alone.
        assert r["plainFooter"] == [[2, "Tool", 289], [2, "2 / 3", 289]], (key, r["plainFooter"])


def test_the_pdf_builder_in_real_browsers():
    _check(_report())


if __name__ == "__main__":
    result = probe()
    if "--json" in sys.argv:
        print(json.dumps(result))
    else:
        _check(result)
        print("pdf builder probe: OK in", ", ".join(sorted(result)))
