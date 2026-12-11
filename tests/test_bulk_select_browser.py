"""Bulk select acts on the rows a person sees (owner, 11 December 2026).

He showed 25 of 104 unconfirmed subscribers on the Case Guide's Subscribers
page, ticked "Select all", and Delete offered to delete 104: the header box
ticked the rows on the other pages too, which the table hides. Since 1.132.0
bulk-select.js counts, ticks and sends only the rows on screen, and a row
loses its tick when the page, a search or a filter hides it.

This drives the real dashboard-table.js and bulk-select.js in Chromium and
in WebKit (Safari's engine) under a strict Content-Security-Policy, on a
table of 104 rows shown 25 at a time, and records the ids the bar posts.

Needs Playwright with Chromium and WebKit, as tests/test_tables_default_browser.py.
Run directly for the raw report:
    ~/.local/phronon-browser/venv/bin/python tests/test_bulk_select_browser.py
"""
from __future__ import annotations

import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

HERE = Path(__file__).resolve().parent.parent
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'"
ROWS = 104


def _page() -> str:
    rows = "".join(f'<tr><td class="col-check"><input type="checkbox" class="bulk-cb" value="{i}" aria-label="Select {i}"></td>'
                   f'<td>reader{i:03d}@example.test</td><td>{"confirmed" if i % 2 else "pending"}</td></tr>'
                   for i in range(1, ROWS + 1))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title></head><body>'
            '<div class="bo-table-wrap"><table class="bo-table" id="subs-table" data-bulk-bar="subs-bar" '
            'data-bulk-count="subs-count" data-csrf="token-1"><thead><tr>'
            '<th class="col-check"><input type="checkbox" class="bulk-select-all" aria-label="Select all"></th>'
            f'<th>E-mail address</th><th data-filter>Status</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<div class="bulk-bar" id="subs-bar" hidden><span><span id="subs-count">0</span> selected</span>'
            '<button type="button" data-bulk-url="/bulk" data-bulk-action="delete" data-bulk-confirm="Delete {n}?">Delete</button>'
            '<button class="bulk-deselect" type="button">clear</button></div>'
            '<script src="/dashboard-table.js" defer></script><script src="/all-local.js" defer></script>'
            '<script src="/bulk-select.js" defer></script></body></html>')


POSTED: list = []


class _Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 (http.server's name)
        if self.path in ("/dashboard-table.js", "/bulk-select.js"):
            self._send(200, (HERE / self.path[1:]).read_bytes(), "text/javascript")
        elif self.path == "/all-local.js":
            self._send(200, b"'use strict';\ninitAllTables();\n", "text/javascript")
        elif self.path == "/":
            self._send(200, _page().encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"", "text/plain")

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        POSTED.append(parse_qs(body).get("ids", []))
        self._send(200, b"<!doctype html><title>done</title>", "text/html")

    def log_message(self, *args):
        pass


def _state(page) -> dict:
    return page.evaluate("""(() => ({
      count: document.getElementById('subs-count').textContent,
      bar: !document.getElementById('subs-bar').hidden,
      ticked: document.querySelectorAll('#subs-table input.bulk-cb:checked').length,
      shown: [...document.querySelectorAll('#subs-table tbody tr')].filter(r => r.style.display !== 'none').length,
    }))()""")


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
                asked: list = []
                page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                seen: dict = {}

                page.goto(base + "/")
                page.wait_for_timeout(250)
                seen["start"] = _state(page)
                page.check(".bulk-select-all")
                seen["all_on_first_page"] = _state(page)
                page.once("dialog", lambda d: (asked.append(d.message), d.dismiss()))
                page.click("[data-bulk-url]")
                page.wait_for_timeout(100)
                page.click("#subs-pagination button:has-text('Next')")
                page.wait_for_timeout(100)
                seen["next_page"] = _state(page)
                seen["header_box_after_next"] = page.is_checked(".bulk-select-all")

                page.check("input.bulk-cb[value='26']")
                page.check("input.bulk-cb[value='27']")
                page.fill("#subs-search", "reader027")
                page.wait_for_timeout(100)
                seen["searched_away_one"] = _state(page)
                page.fill("#subs-search", "")
                page.select_option("#subs-page-size", "0")
                page.wait_for_timeout(100)
                page.check(".bulk-select-all")
                seen["all_when_all_shown"] = _state(page)
                page.select_option("#subs-filter-0", "pending")
                page.wait_for_timeout(100)
                seen["filtered_to_pending"] = _state(page)
                page.once("dialog", lambda d: (asked.append(d.message), d.accept()))
                with page.expect_navigation():
                    page.click("[data-bulk-url]")
                seen["asked"] = asked
                seen["posted_ids"] = sorted(int(i) for i in POSTED.pop()) if POSTED else None
                seen["errors"] = errors
                report[engine.name] = seen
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


def test_select_all_ticks_the_25_on_screen_and_delete_asks_about_25():
    for engine, seen in _seen().items():
        assert seen["start"] == {"count": "0", "bar": False, "ticked": 0, "shown": 25}, (engine, seen)
        assert seen["all_on_first_page"] == {"count": "25", "bar": True, "ticked": 25, "shown": 25}, (engine, seen)
        assert seen["asked"][0] == "Delete 25?", (engine, seen["asked"])


def test_rows_that_leave_the_screen_lose_their_tick():
    for engine, seen in _seen().items():
        assert seen["next_page"] == {"count": "0", "bar": False, "ticked": 0, "shown": 25}, (engine, seen)
        assert seen["header_box_after_next"] is False, engine
        assert seen["searched_away_one"] == {"count": "1", "bar": True, "ticked": 1, "shown": 1}, (engine, seen)


def test_the_bar_posts_only_the_ticked_rows_on_screen():
    pending = [i for i in range(1, ROWS + 1) if i % 2 == 0]
    for engine, seen in _seen().items():
        assert seen["all_when_all_shown"]["count"] == str(ROWS), (engine, seen)
        assert seen["filtered_to_pending"] == {"count": "52", "bar": True, "ticked": 52, "shown": 52}, (engine, seen)
        assert seen["asked"][1] == "Delete 52?", (engine, seen["asked"])
        assert seen["posted_ids"] == pending, (engine, seen["posted_ids"])


def test_no_page_raised_an_error():
    for engine, seen in _seen().items():
        assert seen["errors"] == [], (engine, seen["errors"])


if __name__ == "__main__":
    print(json.dumps(run_probe()))
