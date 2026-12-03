"""A browser in which a passkey was just ADDED shows the passkey first at the
next sign-in (owner, 1 December 2026).

Until 1.125.0 passkeys.js set its marker only after a sign-in WITH a passkey.
The owner added a passkey on a site's new address and still got the e-mail and
password form, where every other project showed him "Sign in with a passkey":
those had seen a passkey sign-in before. Adding one now sets the same marker.

This drives the real master in Chromium and in WebKit (Safari's engine) under
a strict Content-Security-Policy, with a stand-in for the browser's passkey
dialog, and checks:

  * a passkey added on the account page: the marker is set, and the sign-in
    page of the same site then hides the form and shows the passkey button
    with "Use e-mail and password instead";
  * a prompt the person cancelled, or a refusal by the server: no marker, and
    the sign-in page keeps its form.

Needs Playwright with Chromium and WebKit, as tests/test_passkeys_browser.py.
Run directly for the raw report:
    ~/.local/phronon-browser/venv/bin/python tests/test_passkey_marker_when_added.py
"""
from __future__ import annotations

import base64
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "passkeys.js"
BROWSER_VENV_PY = Path.home() / ".local/phronon-browser/venv/bin/python"
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'"
MARKER = "phronon-passkey-signin"

ACCOUNT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>account</title></head>
<body>
  <div data-passkey-register hidden data-options-url="%s" data-submit-url="/reg-submit" data-csrf="token-1">
    <input type="text" data-passkey-name value="MacBook">
    <input type="password" data-passkey-password value="the-password">
    <button type="button" id="add" data-passkey-start>Add a passkey</button>
    <p id="status" data-passkey-status role="status"></p>
  </div>
  <script src="/passkeys.js"></script>
</body></html>
"""

LOGIN = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>sign in</title></head>
<body>
  <form id="login" method="post" action="/password">
    <input name="email" id="email" autocomplete="username webauthn">
    <input name="password" type="password">
    <button type="submit">Log in</button>
  </form>
  <div data-passkey-login hidden data-options-url="/options" data-submit-url="/submit"
       data-autofill-url="/options" data-csrf="token-1">
    <p data-passkey-or>or</p>
    <button type="button" id="start" data-passkey-start>Sign in with a passkey</button>
    <p id="back" data-passkey-use-password hidden><a href="/login">Use e-mail and password instead</a></p>
    <p data-passkey-status role="status"></p>
  </div>
  <script src="/passkeys.js"></script>
</body></html>
"""

# The stand-in for the browser's passkey dialog: creating a passkey answers
# with a stand-in credential, or is cancelled when the page says so; a
# sign-in request waits (conditional) or is refused (modal), as with no passkey.
STAND_IN = r"""
(() => {
  if (!window.PublicKeyCredential) window.PublicKeyCredential = function () {};
  PublicKeyCredential.isConditionalMediationAvailable = () => Promise.resolve(true);
  CredentialsContainer.prototype.create = () => window.__cancel
    ? Promise.reject(new DOMException('cancelled', 'NotAllowedError'))
    : Promise.resolve({toJSON: () => ({id: 'stand-in', type: 'public-key'})});
  CredentialsContainer.prototype.get = (opts) => new Promise((_, reject) => {
    if (opts.signal) opts.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
  });
})();
"""


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


class _Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 (http.server's name)
        if self.path == "/passkeys.js":
            self._send(200, SCRIPT.read_bytes(), "text/javascript")
        elif self.path.startswith("/login"):
            self._send(200, LOGIN.encode(), "text/html; charset=utf-8")
        elif self.path.startswith("/account-refused"):
            self._send(200, (ACCOUNT % "/reg-refused").encode(), "text/html; charset=utf-8")
        else:
            self._send(200, (ACCOUNT % "/reg-options").encode(), "text/html; charset=utf-8")

    def do_POST(self):  # noqa: N802
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/reg-options":
            body = {"challenge": _b64(b"c" * 32), "rp": {"name": "probe", "id": "127.0.0.1"},
                    "user": {"id": _b64(b"user-1"), "name": "a@example.test", "displayName": "A"},
                    "pubKeyCredParams": [{"type": "public-key", "alg": -7}], "timeout": 60000,
                    "excludeCredentials": []}
            self._send(200, json.dumps(body).encode(), "application/json")
        elif self.path == "/reg-refused":
            self._send(400, b'{"error": "That password is not right."}', "application/json")
        elif self.path == "/reg-submit":
            self._send(200, b'{"ok": true}', "application/json")
        elif self.path == "/options":
            body = {"challenge": _b64(b"d" * 32), "timeout": 60000, "rpId": "127.0.0.1",
                    "allowCredentials": [], "userVerification": "required"}
            self._send(200, json.dumps(body).encode(), "application/json")
        else:
            self._send(404, b"{}", "application/json")

    def log_message(self, *args):
        pass


def _reloading(e: Exception) -> bool:
    """True for the error a read meets while the page reloads itself."""
    return "Execution context was destroyed" in str(e)


def _wait(page, condition) -> bool:
    for _ in range(250):
        try:
            if condition():
                return True
        except Exception as e:
            if not _reloading(e):
                raise
        page.wait_for_timeout(20)
    return False


def _read(page, expression: str):
    """Evaluate once the page has settled, reading again if it reloads meanwhile."""
    for _ in range(50):
        try:
            page.wait_for_load_state()
            return page.evaluate(expression)
        except Exception as e:
            if not _reloading(e):
                raise
            page.wait_for_timeout(20)
    return page.evaluate(expression)


VIEW = """(() => { const seen = e => !!e && !e.hidden && getComputedStyle(e).display !== 'none';
  return {form: seen(document.getElementById('login')), button: seen(document.getElementById('start')),
          back: seen(document.getElementById('back'))}; })()"""


def _case(browser, base: str, path: str, *, cancel: bool = False) -> dict:
    context = browser.new_context()
    context.add_init_script(("window.__cancel = true;" if cancel else "") + STAND_IN)
    page = context.new_page()
    errors: list = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "400" not in m.text else None)
    page.goto(base + path)
    before = page.evaluate(f"localStorage.getItem('{MARKER}')")
    page.click("#add")
    if cancel or "refused" in path:
        _wait(page, lambda: page.evaluate("document.getElementById('status').textContent") not in ("", "Follow the prompt on your device…"))
        said = page.evaluate("document.getElementById('status').textContent")
    else:
        _wait(page, lambda: page.evaluate(f"localStorage.getItem('{MARKER}')") == "1")
        said = "added"
    page.wait_for_timeout(300)        # the page reloads itself after a passkey was added
    after = _read(page, f"localStorage.getItem('{MARKER}')")
    page.goto(base + "/login")
    page.wait_for_timeout(300)
    result = {"before": before, "after": after, "said": said, "sign_in_page": page.evaluate(VIEW), "errors": errors}
    context.close()
    return result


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
                report[engine.name] = {
                    "added": _case(browser, base, "/account"),
                    "cancelled": _case(browser, base, "/account", cancel=True),
                    "refused": _case(browser, base, "/account-refused"),
                }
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


def test_a_browser_that_added_a_passkey_shows_the_passkey_first_and_no_other_does():
    report = _report()
    assert set(report) == {"chromium", "webkit"}
    for browser, cases in report.items():
        for case, got in cases.items():
            assert got["errors"] == [], f"{browser}, {case}: {got['errors']}"
            assert got["before"] is None, f"{browser}, {case}: a new browser has no marker"

        added = cases["added"]
        assert added["after"] == "1", f"{browser}: adding a passkey left no marker: {added}"
        assert added["sign_in_page"] == {"form": False, "button": True, "back": True}, (
            f"{browser}: after adding a passkey the sign-in page did not put the passkey first: {added}")

        for case, words in (("cancelled", "Cancelled"), ("refused", "That password is not right.")):
            got = cases[case]
            assert words in got["said"], f"{browser}, {case}: {got}"
            assert got["after"] is None, f"{browser}, {case}: a marker without a passkey: {got}"
            assert got["sign_in_page"] == {"form": True, "button": True, "back": False}, (
                f"{browser}, {case}: the sign-in page lost its form: {got}")


if __name__ == "__main__":
    print(json.dumps(run_probe()))
