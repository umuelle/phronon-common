"""The table standard as a default (owner, 3 December 2026).

He opened the Users page of a project and asked why it had no search, no
sorting, no filters and no choice of rows per page "like all other projects".
The shared Users page had lost them in the teaching tools on 14 November: each
tool's own script still called initSortableTable('users-table', 'users-search',
…), and the shared template no longer had a field of that name, so the call
did nothing. Since 1.126.0 the table says `data-table-auto` and the engine
wires it by itself, in every tool.

This drives the real dashboard-table.js in Chromium and in WebKit (Safari's
engine) under a strict Content-Security-Policy and checks:

  * the Users table has ONE search field, a filter for Role and one for
    Status, and a choice of rows per page; searching, filtering and sorting
    change the rows; whether the tool has no call of its own, an older call
    for the same table (loaded before or after), or the engine loaded twice;
  * `initAllTables();` gives every table.bo-table of a page its controls,
    leaves a `data-table="plain"` table alone and gives a `data-table="sort"`
    table the sorting only;
  * without that line, a table that does not ask stays as it is.

Needs Playwright with Chromium and WebKit, as tests/test_passkeys_browser.py.
Run directly for the raw report:
    ~/.local/phronon-browser/venv/bin/python tests/test_tables_default_browser.py
"""
from __future__ import annotations

import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "dashboard-table.js"
SHEET = Path(__file__).resolve().parent.parent / "backoffice-core.css"
#: What Whiteout and Controversy Generator say about every field of a page.
TOOL_SHEET = "input[type=search], select { width: 100%; padding: .5rem .75rem; border: 1.5px solid #999; }\n"
TEMPLATE = Path(__file__).resolve().parent.parent / "account_templates" / "users.html"
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'"

ENGINE = '<script src="/dashboard-table.js"{}></script>'
OLD = '<script src="/old-local.js"{}></script>'
ALL = '<script src="/all-local.js" defer></script>'
#: An older tool's own script, as eight tools still carry it.
OLD_LOCAL = ("'use strict';\n"
             "initSortableTable('users-table', 'users-search', ['name', 'email', 'role', 'status'],\n"
             "  { pageSizeId: 'users-page-size', paginationId: 'users-pagination' });\n")
PEOPLE = [("Wilma Aalto", "wilma@example.test", "Admin", "Active"),
          ("Bo Berg", "bo@example.test", "Instructor", "Active"),
          ("Cai Chen", "cai@example.test", "Instructor", "Inactive")]


def _users_table() -> str:
    rows = "".join(
        f'<tr><td class="col-check"><input type="checkbox"></td><td class="col-name">{n}</td><td>{e}</td>'
        f'<td><span class="role-badge">{r}</span></td><td><span class="state-badge">{s}</span></td>'
        f'<td class="col-actions"><a href="#">Edit</a></td></tr>' for n, e, r, s in PEOPLE)
    return ('<div class="bo-table-wrap"><table class="bo-table" id="users-table" data-table-auto><thead><tr>'
            '<th class="col-check"></th><th class="col-name">Name</th><th>E-mail address</th>'
            '<th class="col-narrow" data-filter>Role</th><th class="col-narrow" data-filter>Status</th>'
            f'<th class="col-actions">Actions</th></tr></thead><tbody>{rows}</tbody></table></div>')


def _page(body: str, head: str = "", foot: str = "") -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>{head}</head>'
            f'<body>{body}{foot}</body></html>')


def _plain(tid: str, extra: str = "") -> str:
    rows = "".join(f"<tr><td>Row {i:02d}</td><td>{i}</td></tr>" for i in range(1, 31))
    return (f'<div class="bo-table-wrap"><table class="bo-table" id="{tid}"{extra}><thead><tr><th>Name</th>'
            f'<th>Number</th></tr></thead><tbody>{rows}</tbody></table></div>')


PAGES = {
    # The Users page: the engine alone, as the shared template loads it.
    "/users-engine-only": _page(_users_table(), foot=ENGINE.format(" defer")),
    # An older tool: engine and its own call in the frame, engine again from the page.
    "/users-old-after": _page(_users_table(), foot=ENGINE.format(" defer") + OLD.format(" defer") + ENGINE.format(" defer")),
    "/users-old-sync": _page(_users_table(), foot=ENGINE.format("") + OLD.format("") + ENGINE.format(" defer")),
    "/users-old-head": _page(_users_table(), head=ENGINE.format("") + OLD.format(""), foot=ENGINE.format(" defer")),
    # A tool with the one line: engine and initAllTables() in the frame, engine again from the page.
    "/users-all": _page(_users_table(), foot=ENGINE.format(" defer") + ALL + ENGINE.format(" defer")),
    "/all": _page(_plain("orders-table") + _plain("totals-table", ' data-table="sort"')
                  + _plain("fixed-table", ' data-table="plain"'), foot=ENGINE.format(" defer") + ALL),
    "/not-asked": _page(_plain("orders-table"), foot=ENGINE.format(" defer")),
    # The look: a tool's own rule for every select, then the shared sheet.
    "/look": _page(_users_table(), head='<link rel="stylesheet" href="/tool.css"><link rel="stylesheet" href="/backoffice-core.css">',
                   foot=ENGINE.format(" defer")),
    # A column whose cells hold a list (a post's keywords).
    "/list": _page('<div class="bo-table-wrap"><table class="bo-table" id="posts-table"><thead><tr><th>Title</th>'
                   '<th data-filter="list">Keywords</th></tr></thead><tbody>'
                   '<tr><td>One</td><td>AI, case teaching</td></tr><tr><td>Two</td><td>case writing</td></tr>'
                   '<tr><td>Three</td><td>AI</td></tr><tr><td>Four</td><td></td></tr></tbody></table></div>',
                   foot=ENGINE.format(" defer") + ALL),
}


class _Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 (http.server's name)
        if self.path == "/dashboard-table.js":
            self._send(200, SCRIPT.read_bytes(), "text/javascript")
        elif self.path == "/backoffice-core.css":
            self._send(200, SHEET.read_bytes(), "text/css")
        elif self.path == "/tool.css":
            self._send(200, TOOL_SHEET.encode(), "text/css")
        elif self.path == "/old-local.js":
            self._send(200, OLD_LOCAL.encode(), "text/javascript")
        elif self.path == "/all-local.js":
            self._send(200, b"'use strict';\ninitAllTables();\n", "text/javascript")
        elif self.path in PAGES:
            self._send(200, PAGES[self.path].encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"", "text/plain")

    def log_message(self, *args):
        pass


SHOWN = "#{} tbody tr:visible"
COUNTS = """(id => { const p = id.replace(/-table$/, '');
  return {search: document.querySelectorAll('#' + p + '-search').length,
          filters: document.querySelectorAll('[id^="' + p + '-filter-"]').length,
          sizes: document.querySelectorAll('#' + p + '-page-size').length,
          sortable: document.querySelectorAll('#' + id + ' th.sortable-col').length}; })"""


def _users(page, base: str, path: str) -> dict:
    page.goto(base + path)
    page.wait_for_timeout(250)
    out = {"controls": page.evaluate(COUNTS + "('users-table')"),
           "rows": page.locator(SHOWN.format("users-table")).count()}
    page.fill("#users-search", "wilma")
    out["searched"] = page.locator(SHOWN.format("users-table")).count()
    page.fill("#users-search", "")
    page.select_option("#users-filter-1", "Inactive")
    out["filtered"] = page.locator(SHOWN.format("users-table")).count()
    page.select_option("#users-filter-1", "")
    names = []
    for _ in range(2):
        page.click("#users-table th.sortable-col >> nth=0")
        names.append(page.inner_text(SHOWN.format("users-table") + " >> nth=0 >> td.col-name"))
    out["first_after_each_click"] = names
    return out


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
                seen = {p: _users(page, base, p) for p in PAGES if p.startswith("/users-")}
                page.goto(base + "/all")
                page.wait_for_timeout(250)
                seen["/all"] = {t: dict(page.evaluate(COUNTS + f"('{t}')"), rows=page.locator(SHOWN.format(t)).count())
                                for t in ("orders-table", "totals-table", "fixed-table")}
                page.goto(base + "/not-asked")
                page.wait_for_timeout(250)
                seen["/not-asked"] = dict(page.evaluate(COUNTS + "('orders-table')"),
                                          rows=page.locator(SHOWN.format("orders-table")).count())
                page.set_viewport_size({"width": 1280, "height": 800})
                page.goto(base + "/look")
                page.wait_for_timeout(250)
                seen["/look"] = page.evaluate("""(() => { const b = id => { const r = document.getElementById(id).getBoundingClientRect();
                    return {top: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height)}; };
                  return {search: b('users-search'), role: b('users-filter-0'), status: b('users-filter-1'), size: b('users-page-size'),
                          all: [...document.querySelectorAll('#users-filter-0 option, #users-filter-1 option')].filter(o => !o.value).map(o => o.textContent)}; })()""")
                page.goto(base + "/list")
                page.wait_for_timeout(250)
                options = page.evaluate("[...document.querySelectorAll('#posts-filter-0 option')].map(o => o.textContent)")
                page.select_option("#posts-filter-0", "AI")
                seen["/list"] = {"options": options, "with_ai": page.locator(SHOWN.format("posts-table")).count()}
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


FULL = {"search": 1, "filters": 2, "sizes": 1, "sortable": 4}


def test_the_users_table_has_its_controls_once_whatever_the_tool_loads():
    for engine, seen in _seen().items():
        for path, got in seen.items():
            if not path.startswith("/users-"):
                continue
            where = f"{engine} {path}: {got}"
            assert got["controls"] == FULL, where
            assert got["rows"] == 3 and got["searched"] == 1 and got["filtered"] == 1, where
            first, second = got["first_after_each_click"]
            assert {first, second} == {"Bo Berg", "Wilma Aalto"}, where


def test_one_line_gives_every_table_of_a_page_its_controls():
    for engine, seen in _seen().items():
        got = seen["/all"]
        assert got["orders-table"] == {"search": 1, "filters": 0, "sizes": 1, "sortable": 2, "rows": 25}, (engine, got)
        assert got["totals-table"] == {"search": 0, "filters": 0, "sizes": 0, "sortable": 2, "rows": 30}, (engine, got)
        assert got["fixed-table"] == {"search": 0, "filters": 0, "sizes": 0, "sortable": 0, "rows": 30}, (engine, got)


def test_a_table_that_does_not_ask_is_left_alone_without_that_line():
    for engine, seen in _seen().items():
        assert seen["/not-asked"] == {"search": 0, "filters": 0, "sizes": 0, "sortable": 0, "rows": 30}, (engine, seen)


def test_the_controls_stand_in_one_row_whatever_a_tool_says_about_selects():
    """Owner, 3 December 2026: "the filtering is ugly". In Whiteout and
    Controversy Generator each filter was a bare field across the whole page
    on a line of its own; the model is Controversy Generator's Items page."""
    for engine, seen in _seen().items():
        look = seen["/look"]
        assert look["role"]["top"] == look["status"]["top"], (engine, look)
        assert abs(look["search"]["top"] - look["role"]["top"]) <= 1, (engine, look)
        assert look["search"]["height"] == look["role"]["height"] == look["status"]["height"], (engine, look)
        assert look["role"]["width"] < 320 and look["status"]["width"] < 320, (engine, look)
        assert look["size"]["width"] < 120 and look["size"]["top"] < look["search"]["top"], (engine, look)
        assert look["all"] == ["All roles", "All statuses"], (engine, look)


def test_a_column_of_lists_filters_by_any_one_of_its_entries():
    for engine, seen in _seen().items():
        assert seen["/list"] == {"options": ["All keywords", "AI", "case teaching", "case writing"], "with_ai": 2}, (engine, seen["/list"])


def test_no_page_raised_an_error():
    for engine, seen in _seen().items():
        assert seen["errors"] == [], (engine, seen["errors"])


def test_the_shared_users_page_asks_for_the_standard_and_loads_the_engine():
    text = TEMPLATE.read_text(encoding="utf-8")
    table = text[text.index('id="users-table"'):]
    assert "data-table-auto" in table[:200]
    assert '<th class="col-narrow" data-filter>Role</th>' in text
    assert '<th class="col-narrow" data-filter>Status</th>' in text
    assert "asset('/static/js/dashboard-table.js')" in text[text.index("{% block scripts %}"):]


if __name__ == "__main__":
    print(json.dumps(run_probe()))
