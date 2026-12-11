"""What the step before changed is marked on the educator's frame (owner,
11 December 2026; TO DO FL-167).

This drives the real preview-marks.js with the real backoffice-core.css in
Chromium and in WebKit (Safari's engine) under a strict Content-Security-Policy:
the first match of each selector is marked, a selector the browser refuses is
skipped without costing the others, a table row is filled yellow and anything
else only outlined, so white text on a coloured box stays readable.

Needs Playwright with Chromium and WebKit, as tests/test_bulk_select_browser.py.
Run directly for the raw report:
    ~/.local/phronon-browser/venv/bin/python tests/test_preview_marks_browser.py
"""
from __future__ import annotations

import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'"
MARKS = ['tr[data-name="alex"]', "div.box", "[data-count]", "a[[broken", "#nothing-here"]


def _page() -> str:
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
            '<link rel="stylesheet" href="/backoffice-core.css"></head><body>'
            '<table><tbody><tr data-name="alex"><td>Alex</td></tr><tr data-name="alex"><td>Alex again</td></tr>'
            '<tr data-name="sam"><td>Sam</td></tr></tbody></table>'
            '<div class="box" id="box">Phase 2 is open</div><p><span data-count>3 of 5</span> submitted</p>'
            f'<script type="application/json" id="preview-marks">{json.dumps(MARKS)}</script>'
            '<script src="/preview-marks.js" defer></script></body></html>')


class _Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 (http.server's name)
        if self.path == "/preview-marks.js":
            self._send(200, (HERE / "preview-marks.js").read_bytes(), "text/javascript")
        elif self.path == "/backoffice-core.css":
            # the box is white text on a coloured ground, as Whiteout's phase box
            css = (HERE / "backoffice-core.css").read_bytes() + b"\n.box { background: #2e5d8a; color: #fff; }\n"
            self._send(200, css, "text/css")
        elif self.path == "/":
            self._send(200, _page().encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"", "text/plain")

    def log_message(self, *args):
        pass


def run_probe() -> dict:
    from playwright.sync_api import sync_playwright

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    report: dict = {}
    try:
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                browser = engine.launch()
                page = browser.new_page()
                errors: list = []
                page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                page.goto(base + "/")
                page.wait_for_timeout(250)
                report[engine.name] = page.evaluate("""(() => ({
                  marked: [...document.querySelectorAll('.preview-changed')].map(e => e.textContent.trim()),
                  row_cell: getComputedStyle(document.querySelector('tr.preview-changed td')).backgroundColor,
                  box_ground: getComputedStyle(document.getElementById('box')).backgroundColor,
                  box_outline: getComputedStyle(document.getElementById('box')).outlineStyle,
                }))()""") | {"errors": errors}
                browser.close()
    finally:
        server.shutdown()
    return report


def _report() -> dict:
    try:
        import playwright  # noqa: F401
    except ImportError:
        import pytest   # here, so the browser venv can run this file without it
        if not BROWSER_VENV_PY.exists():
            pytest.skip("needs Playwright (the browser venv, see server-ops/browser_submit_check.py)")
        out = subprocess.run([str(BROWSER_VENV_PY), __file__], capture_output=True, text=True, timeout=300)
        assert out.returncode == 0, out.stderr[-2000:]
        return json.loads(out.stdout)
    return run_probe()


_CACHE: dict = {}


def _seen() -> dict:
    if not _CACHE:
        _CACHE.update(_report())
    return _CACHE


def test_the_first_match_of_each_selector_is_marked_and_a_bad_one_costs_nothing():
    for engine, seen in _seen().items():
        assert seen["marked"] == ["Alex", "Phase 2 is open", "3 of 5"], (engine, seen)
        assert seen["errors"] == [], (engine, seen["errors"])


def test_a_row_is_filled_and_a_coloured_box_keeps_its_ground():
    for engine, seen in _seen().items():
        assert seen["row_cell"] == "rgb(255, 243, 176)", (engine, seen)
        assert seen["box_ground"] == "rgb(46, 93, 138)" and seen["box_outline"] == "solid", (engine, seen)


if __name__ == "__main__":
    print(json.dumps(run_probe()))
