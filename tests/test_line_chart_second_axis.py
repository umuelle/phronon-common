"""A line chart with a second measure on a right axis (owner, 28 December 2026).

Peak Season's outcome simulator shows company value (thousands, and below zero for
a hotel in debt) and valley health (0 to 100) over the seasons. `drawLine` puts a
series with `axis: 'right'` on a right axis of its own, in the series' colour.

What would go red: the second line drawn on the first one's scale, a right axis
missing or in another colour, or a chart without a second axis that gains one.

Needs Playwright; on this Mac it lives in the browser venv, and the probe is
re-run under it when the interpreter running pytest lacks it.
    ~/.local/phronon-browser/venv/bin/python tests/test_line_chart_second_axis.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent / "svg-charts.js"
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>second axis probe</title></head>
<body><div id="two"></div><div id="one"></div>
<script src="/svg-charts.js"></script><script src="/probe.js"></script></body></html>
"""

PROBE_JS = r"""
'use strict';
var AMBER = '#b45309';
var value = { label: 'Company value', values: [950, 1900, -500], color: '#171717' };
window.PhrononCharts.drawLine(document.getElementById('two'),
  [value, { label: 'Valley health', values: [100, 50, 0], color: AMBER, axis: 'right' }],
  { cats: ['Start', '1', '2'], yMin: -500, yMax: 2000, yStep: 500, y2Min: 0, y2Max: 100, y2Step: 20,
    y2Label: 'Valley health', legend: true, pointValues: false, aria: 'two' });
window.PhrononCharts.drawLine(document.getElementById('one'), [value],
  { cats: ['Start', '1', '2'], aria: 'one' });
function all(root, css) { return Array.prototype.slice.call(document.querySelectorAll(root + ' ' + css)); }
window.__probe = {
  ticks: all('#two', 'text[data-axis="right"]:not([transform])').map(function (t) { return [t.textContent, Number(t.getAttribute('y')) - 4]; }),
  colours: all('#two', 'text[data-axis="right"]').map(function (t) { return t.getAttribute('fill'); }),
  health: all('#two', 'circle[fill="' + AMBER + '"]').map(function (c) { return Number(c.getAttribute('cy')); }),
  value: all('#two', 'circle[fill="#171717"]').map(function (c) { return Number(c.getAttribute('cy')); }),
  plainRight: all('#one', '[data-axis="right"]').length,
  plainWidth: Math.max.apply(null, all('#one', 'line').map(function (l) { return Number(l.getAttribute('x2')); })),
};
"""


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (http.server's name)
        files = {
            "/": (PAGE.encode(), "text/html; charset=utf-8"),
            "/svg-charts.js": (ENGINE.read_bytes(), "text/javascript; charset=utf-8"),
            "/probe.js": (PROBE_JS.encode(), "text/javascript; charset=utf-8"),
        }
        body, ctype = files.get(self.path, (b"not found", "text/plain"))
        self.send_response(200 if self.path in files else 404)
        self.send_header("Content-Type", ctype)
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
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                errors: list = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(url)
                res = page.evaluate("window.__probe") or {}
                res["errors"] = errors
                return res
            finally:
                browser.close()
    finally:
        server.shutdown()


def _report() -> dict:
    try:
        import playwright.sync_api  # noqa: F401
        return probe()
    except ImportError:
        pass
    import pytest
    if not BROWSER_VENV_PY.exists():
        pytest.skip("playwright is not installed (browser venv: "
                    "server-ops/browser_submit_check.py has the two install lines)")
    run = subprocess.run([str(BROWSER_VENV_PY), __file__, "--json"],
                         capture_output=True, text=True, timeout=240,
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_the_second_series_has_a_right_axis_of_its_own_scale_and_colour():
    res = _report()
    assert res["errors"] == [], res["errors"]
    assert [name for name, _y in res["ticks"]] == ["0", "20", "40", "60", "80", "100"], res["ticks"]
    assert set(res["colours"]) == {"#b45309"} and len(res["colours"]) == 7, "six numbers and the title"
    at = dict(res["ticks"])
    assert res["health"][0] == at["100"] and res["health"][2] == at["0"]
    assert abs(res["health"][1] - (at["0"] + at["100"]) / 2) < 0.01
    # -500 to 2000 on the left: the low end is the bottom, and 950 stands at 58% of the height
    assert res["value"][2] == at["0"]
    assert abs((at["0"] - res["value"][0]) / (at["0"] - at["100"]) - 0.58) < 0.001


def test_a_chart_without_a_second_series_keeps_its_full_width():
    res = _report()
    assert res["plainRight"] == 0 and res["plainWidth"] == 870


if __name__ == "__main__":
    out = probe()
    print(json.dumps(out) if "--json" in sys.argv else json.dumps(out, indent=1))
