"""The join card's pictures and its session code, in real browsers.

A page with the fleet's card, the real share-card.css, share-card-download.js
and a tool's own html2canvas is served under a strict Content-Security-Policy
and driven in Chromium and WebKit. What would go red:

  * "Copy image" missing, putting nothing or something else than a PNG of the
    card on the clipboard, or leaving the card changed (the QR swapped for a
    picture, the buttons hidden or disabled);
  * a tool's own words (data-copy-image-label ...) not used;
  * a refused clipboard that says nothing, or a browser that cannot copy
    pictures showing a button that does nothing;
  * "Download JPG" no longer giving <code>.jpg;
  * a session code of 6 to 10 characters on more than one line, or cut, on a
    projector, a small window, a phone or on paper, or a 6-character code
    smaller on the projector than the 4.4rem it always had.

html2canvas comes from a tool's static/vendor/ beside this package; without
one the test skips and says so. Needs Playwright, as test_country_other_browser.py.
Run directly for the raw report:
    ~/.local/phronon-browser/venv/bin/python tests/test_share_card_browser.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PACKAGE = Path(__file__).resolve().parent.parent
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'"
#: WMWMWM, all the widest capitals, may take two lines in a narrow box; no
#: code may ever be cut.
WIDEST = "WMWMWM"
CODES = ["ABC123", WIDEST, "KELLOGG7", "SINGLE0001"]
SIZES = {"projector": (1440, 900), "small window": (760, 900), "phone": (375, 812)}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>card probe</title>
<link rel="stylesheet" href="/share-card.css"><link rel="stylesheet" href="/page.css"></head>
<body><div class="share-page"><div class="share-card">
  <div class="share-card__header">
    <div><p class="share-eyebrow">Tool</p><h1>Join the Session</h1></div>
    <div class="print-hide">
      <button type="button" class="share-btn" data-share-download data-share-code="{code}" {words}>Download JPG</button>
      <button type="button" class="share-btn" id="print">Print</button>
      <button type="button" class="share-btn">Close</button>
    </div>
  </div>
  <div class="share-card__body">
    <div class="share-column share-column--qr"><h2>Scan</h2><div class="share-qr">
      <svg viewBox="0 0 10 10" xmlns="http://www.w3.org/2000/svg"><path d="M0 0h10v10h-10z" fill="#c00000"/></svg>
    </div></div>
    <div class="share-column share-column--join">
      <div class="share-step"><p class="share-step__label">Enter:</p><div class="share-class-code">{code}</div></div>
      <div class="share-step"><div class="share-url-block"><a class="share-url">https://example.org/join?code={code}</a></div></div>
    </div>
  </div>
</div></div>
<script src="/before.js"></script><script src="/html2canvas.js"></script><script src="/share-card-download.js"></script>
</body></html>"""
WORDS = 'data-copy-image-label="Bild kopieren" data-copied-label="Kopiert!" data-copy-failed-label="Ging nicht."'

#: Stands in for the system clipboard, which a headless WebKit does not have:
#: it takes what the page hands to write(), and can refuse.
BEFORE = {
    "take": """window.taken = [];
      Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {write: function (items) {
        window.wroteInsideClick = window.inClick === true;
        return Promise.resolve(items[0].getType('image/png')).then(function (b) { window.taken.push(b); });
      }}});
      document.addEventListener('click', function () { window.inClick = true;
        setTimeout(function () { window.inClick = false; }, 0); }, true);""",
    "refuse": """Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
        write: function () { return Promise.reject(new Error('no')); }}});""",
    "cannot": "delete window.ClipboardItem; window.ClipboardItem = undefined;",
    "real": "",
}


def _html2canvas() -> Path | None:
    return next(iter(sorted(PACKAGE.parent.glob("*/static/vendor/html2canvas-*.min.js"))), None)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (http.server's name)
        url = urlparse(self.path)
        ask = {k: v[0] for k, v in parse_qs(url.query).items()}
        js, css = "text/javascript", "text/css"
        if url.path == "/share-card.css":
            body, kind = (PACKAGE / "share-card.css").read_bytes(), css
        elif url.path == "/page.css":
            body, kind = b"*{box-sizing:border-box;margin:0} body{font-family:sans-serif}", css
        elif url.path == "/share-card-download.js":
            body, kind = (PACKAGE / "share-card-download.js").read_bytes(), js
        elif url.path == "/html2canvas.js":
            body, kind = _html2canvas().read_bytes(), js
        elif url.path == "/before.js":
            mode = parse_qs(urlparse(self.headers.get("Referer", "")).query).get("mode", ["real"])[0]
            body, kind = BEFORE[mode].encode(), js
        else:
            page = PAGE.format(code=ask.get("code", "ABC123"), words=WORDS if "words" in ask else "")
            body, kind = page.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


#: The picture's type, size and the colour in the middle of the QR (the SVG is
#: red: a blank one is the fault html2canvas is known for).
LOOK_AT = """async blob => {
  const bmp = await createImageBitmap(blob);
  const c = document.createElement('canvas'); c.width = bmp.width; c.height = bmp.height;
  const x = c.getContext('2d'); x.drawImage(bmp, 0, 0);
  const card = document.querySelector('.share-card').getBoundingClientRect();
  const qr = document.querySelector('.share-qr').getBoundingClientRect();
  const b = document.querySelector('[data-share-copy]').getBoundingClientRect();
  const at = (r, dx) => Array.from(x.getImageData((r.left - card.left + dx) * 2, (r.top - card.top + r.height / 2) * 2, 1, 1).data);
  return {type: blob.type, wide: Math.abs(bmp.width - card.width * 2) < 4, qr: at(qr, qr.width / 2),
          buttonEdge: at(b, 0), header: at(b, -3)};
}"""
STATE = """() => ({svgs: document.querySelectorAll('.share-qr svg').length,
  controls: getComputedStyle(document.querySelector('.print-hide')).visibility,
  disabled: document.querySelectorAll('button:disabled').length,
  labels: Array.from(document.querySelectorAll('.print-hide button')).map(b => b.textContent)})"""
CODE = """() => { const el = document.querySelector('.share-class-code'); const r = document.createRange();
  r.selectNodeContents(el); const tops = new Set(Array.from(r.getClientRects()).map(q => Math.round(q.top)));
  return {lines: tops.size, cut: el.scrollWidth > el.clientWidth + 1, px: parseFloat(getComputedStyle(el).fontSize),
          sideways: document.documentElement.scrollWidth > innerWidth + 1}; }"""


def _until(page, expression: str) -> None:
    """Playwright's wait_for_function needs eval, which the page's policy forbids."""
    for _ in range(200):
        if page.evaluate(expression):
            return
        page.wait_for_timeout(50)
    raise AssertionError(f"never true: {expression}")


def run_probe() -> dict:
    from playwright.sync_api import sync_playwright

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    report: dict = {}
    try:
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                browser = engine.launch()
                context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 900})
                page = context.new_page()
                errors: list = []
                alerts: list = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                # html2canvas adds a <style> of its own to its copy of the page and
                # the policy refuses it; the picture is right without it (checked below).
                page.on("console", lambda m: errors.append(m.text)
                        if m.type == "error" and "style" not in m.text else None)
                page.on("dialog", lambda d: (alerts.append(d.message), d.accept()))
                got: dict = {"errors": errors, "alerts": alerts}

                page.goto(base + "?mode=take&words=1")
                got["before"] = page.evaluate(STATE)
                page.click("[data-share-copy]")
                _until(page, "window.taken.length === 1")
                _until(page, "document.querySelector('[data-share-copy]').textContent === 'Kopiert!'")
                got["said"] = page.evaluate(STATE)["labels"]
                got["inside_click"] = page.evaluate("window.wroteInsideClick")
                got["picture"] = page.evaluate(f"({LOOK_AT})(window.taken[0])")
                _until(page, "document.querySelector('[data-share-copy]').textContent === 'Bild kopieren'")
                got["after"] = page.evaluate(STATE)
                with page.expect_download() as d:
                    page.click("[data-share-download]")
                got["file"] = d.value.suggested_filename
                _until(page, "!document.querySelector('button:disabled')")
                got["after_download"] = page.evaluate(STATE)

                page.goto(base + "?mode=refuse")
                page.click("[data-share-copy]")
                _until(page, "!document.querySelector('button:disabled')")
                got["after_refusal"] = page.evaluate(STATE)
                page.goto(base + "?mode=cannot")
                got["cannot"] = page.evaluate(STATE)["labels"]

                if engine.name == "chromium":     # the system's own clipboard, end to end
                    context.grant_permissions(["clipboard-read", "clipboard-write"])
                    page.goto(base + "?mode=real")
                    page.click("[data-share-copy]")
                    _until(page, "document.querySelector('[data-share-copy]').textContent === 'Copied!'")
                    got["clipboard"] = page.evaluate(
                        "async () => (await navigator.clipboard.read()).flatMap(i => i.types)")

                got["codes"] = {}
                for code in CODES:
                    page.goto(f"{base}?code={code}")
                    for name, (w, h) in SIZES.items():
                        page.set_viewport_size({"width": w, "height": h})
                        got["codes"][f"{code}, {name}"] = page.evaluate(CODE)
                    page.set_viewport_size({"width": 718, "height": 1000})   # A4 inside its margins
                    page.emulate_media(media="print")
                    got["codes"][f"{code}, paper"] = page.evaluate(CODE)
                    page.emulate_media(media="screen")
                report[engine.name] = got
                browser.close()
    finally:
        server.shutdown()
    return report


def _report() -> dict:
    import pytest   # here, so the browser venv can run this file without it
    if _html2canvas() is None:
        pytest.skip("no html2canvas beside the package (a tool's static/vendor/ is needed)")
    try:
        import playwright  # noqa: F401
    except ImportError:
        if not BROWSER_VENV_PY.exists():
            pytest.skip("needs Playwright (the browser venv, see server-ops/browser_submit_check.py)")
        out = subprocess.run([str(BROWSER_VENV_PY), __file__], capture_output=True, text=True, timeout=300)
        assert out.returncode == 0, out.stderr[-2000:]
        return json.loads(out.stdout)
    return run_probe()


def test_the_card_can_be_copied_and_its_code_stays_on_one_line():
    report = _report()
    assert set(report) == {"chromium", "webkit"}
    for browser, got in report.items():
        assert got["errors"] == [], f"{browser}: {got['errors']}"
        whole = {"svgs": 1, "controls": "visible", "disabled": 0,
                 "labels": ["Download JPG", "Bild kopieren", "Print", "Close"]}
        assert got["before"] == got["after"] == got["after_download"] == whole, f"{browser}: {got}"
        assert got["said"][1] == "Kopiert!"
        assert got["inside_click"], f"{browser}: write() came after the click; Safari refuses that"
        pic = got["picture"]
        assert pic["type"] == "image/png" and pic["wide"], f"{browser}: {pic}"
        assert pic["qr"][0] > 150 and pic["qr"][1] < 60, f"{browser}: the QR is missing: {pic}"
        assert pic["buttonEdge"] == pic["header"], f"{browser}: the buttons are in the picture: {pic}"
        assert got["file"] == "ABC123.jpg"
        assert got["alerts"] == ["The image could not be copied. Please download it instead."], browser
        assert got["after_refusal"]["disabled"] == 0 and got["after_refusal"]["labels"][1] == "Copy image"
        assert got["cannot"] == ["Download JPG", "Print", "Close"], f"{browser}: a button that cannot work"
        for where, code in got["codes"].items():
            assert not code["cut"] and not code["sideways"], f"{browser}, {where}: {code}"
            assert code["lines"] == 1 or where.startswith(WIDEST), f"{browser}, {where}: {code}"
        assert round(got["codes"]["ABC123, projector"]["px"], 1) == 70.4, browser
    assert report["chromium"]["clipboard"] == ["image/png"]


if __name__ == "__main__":
    sys.stdout.write(json.dumps(run_probe()))
