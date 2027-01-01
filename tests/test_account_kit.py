"""The account kit (FL-083): its routes and gate, driven, and its templates, read.

Two halves.

STATIC (no database, cannot skip): the router answers exactly the paths it
promises, its templates parse and keep the fleet's password-form, CSRF and
recovery-code rules (they used to be checked in each tool's own templates/,
which no longer carry these pages), and the kit's code names no tool.

DRIVEN (a real MySQL, `test_db`; required on CI): a FastAPI app mounts the kit
and its gate from an adapter whose tables and columns are named like no real
tool's (`kit_accounts_*`, `owner_id`), with a stand-in session, CSRF scheme,
sign-in and reset pages, mail module and audit recorder. Every route is
executed and what a person gets is asserted: pages, redirects, cookies, rows,
audit actions and mails; that each adapter field actually changes what it
says it changes; and each of the owner's five rules, (a) to (e), of
4 October 2026.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import secrets
import sys
import types
from pathlib import Path

import bcrypt
import jinja2
import pytest

from phronon_common import account_kit as kit_mod
from phronon_common import lockout, twofactor, view_as
from phronon_common.passwords import MIN_LENGTH
from phronon_common.testing import (assert_form_asks_for_the_shared_hint,
                                    assert_form_does_not_restate_the_rule,
                                    assert_minlength_matches_the_policy)

PKG = Path(kit_mod.__file__).resolve().parent
#: Building blocks a tool's own page imports (macros, tests/test_session_head.py);
#: every other file in the folder is one of the kit's pages.
PARTS = {"session_head.html", "messages.html", "menu.html", "view_switch.html"}
TEMPLATES = sorted(p for p in kit_mod.TEMPLATE_DIR.glob("*.html") if p.name not in PARTS)
BASE = "https://testserver"
SECRET = "kit-test-secret-" + "0" * 32  # pragma: allowlist secret (test value)
PASSWORD = "Kit-test-passphrase-2026"  # pragma: allowlist secret (test value)


# ── static ───────────────────────────────────────────────────────────────────

def test_there_are_templates_to_check():
    assert {p.name for p in TEMPLATES} == {
        "account.html", "account_confirm_email.html", "sign_out.html", "two_factor.html",
        "two_factor_verify.html", "users.html", "user_edit.html"}


def test_the_building_blocks_are_there_and_parse():
    for name in PARTS:
        jinja2.Environment().parse((kit_mod.TEMPLATE_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("tpl", TEMPLATES, ids=lambda p: p.name)
def test_every_template_parses(tpl):
    jinja2.Environment().parse(tpl.read_text(encoding="utf-8"))


@pytest.mark.parametrize("tpl", TEMPLATES, ids=lambda p: p.name)
def test_every_template_renders_inside_the_tools_own_layout(tpl):
    assert '{% extends "backoffice/base.html" %}' in tpl.read_text(encoding="utf-8")


@pytest.mark.parametrize("tpl", TEMPLATES, ids=lambda p: p.name)
def test_no_template_carries_an_inline_style_or_handler(tpl):
    """A page that allows no inline styles (Peak Season's) drops a `style=`
    attribute without a word: until 1.101.0 a red star, two margins and a
    card's width were lost there (FL-147). The look belongs in the shared
    sheets, as a class."""
    html = tpl.read_text(encoding="utf-8")
    assert not re.search(r"<[^>]*\sstyle\s*=", html), "a style attribute; use a class"
    assert "<style" not in html, "a style block; use the shared sheets"
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", html), "an inline event handler"


def test_the_password_form_states_the_shared_policy():
    page = kit_mod.TEMPLATE_DIR / "account.html"
    assert_form_asks_for_the_shared_hint(page, PKG)
    assert_form_does_not_restate_the_rule(page, PKG)
    assert_minlength_matches_the_policy(page, PKG)
    assert f'minlength="{MIN_LENGTH}"' in page.read_text(encoding="utf-8")


@pytest.mark.parametrize("tpl", TEMPLATES, ids=lambda p: p.name)
def test_every_post_form_carries_its_csrf_token(tpl):
    html = tpl.read_text(encoding="utf-8")
    for body in re.findall(r"<form[^>]*method=\"post\"[^>]*>(.*?)</form>", html, re.S | re.I):
        assert 'name="csrf_token"' in body


def test_recovery_codes_only_appear_behind_the_download_lock():
    html = (kit_mod.TEMPLATE_DIR / "two_factor.html").read_text(encoding="utf-8")
    assert "{% for c in codes %}" in html
    assert "data-recovery-codes" in html and "data-recovery-done" in html
    assert "/static/js/recovery-codes.js" in html


def _code_strings(path: Path) -> list[str]:
    """Every string literal in a module except docstrings."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                docstrings.add(id(body[0].value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docstrings]


def test_the_kit_names_no_tool():
    """Where tools differ, the adapter says so. A tool's name in the kit's code
    would be the first branch on it."""
    from phronon_common.registry import TOOLS
    names = set()
    for key, tool in TOOLS.items():
        if key == "phronon":    # the fleet's own name ("your other Phronon tools"), not a tool to branch on
            continue
        names |= {key.lower(), tool.display_name.lower(), tool.short_name.lower()}
    names |= {"drawbridge", "decision room", "mm_pending", "db_pending"}

    def named(text):
        return sorted(n for n in names if re.search(r"\b%s\b" % re.escape(n), text.lower()))

    assert not named(" ".join(_code_strings(PKG / "account_kit.py"))), "the kit's code names a tool"
    for tpl in TEMPLATES:
        assert not named(tpl.read_text(encoding="utf-8")), tpl.name


def test_tables_refuse_anything_but_a_plain_identifier():
    def nothing(*a):
        return None
    for bad in ("admins; DROP TABLE x", "a b", "", "1col", "admins\n"):
        for name in ("accounts", "passkeys", "passkey_owner", "reset_tokens",
                     "reset_token_owner", "reset_token_spent"):
            with pytest.raises(ValueError):
                kit_mod.AccountTables(nothing, nothing, nothing, nothing, nothing, **{name: bad})


def test_install_templates_keeps_the_tools_loader_first_and_runs_once(tmp_path):
    (tmp_path / "backoffice").mkdir()
    (tmp_path / "backoffice" / "base.html").write_text("TOOL BASE {% block content %}{% endblock %}")
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(tmp_path)))
    kit_mod.install_templates(env)
    kit_mod.install_templates(env)
    assert isinstance(env.loader, jinja2.ChoiceLoader) and len(env.loader.loaders) == 2
    assert env.get_template("backoffice/base.html").filename.startswith(str(tmp_path))
    assert env.get_template("account_kit/two_factor_verify.html")


# ── driven ───────────────────────────────────────────────────────────────────

class World:
    """The app, its tables and what it recorded. Built per test."""

    def __init__(self, get_db, tmp_path, clock=None, spent="used", gate=True,
                 pw_col="password_hash", name_col="display_name", view_col=None, **adapter):
        from fastapi import FastAPI, HTTPException
        from fastapi.responses import PlainTextResponse, RedirectResponse
        from fastapi.templating import Jinja2Templates
        from fastapi.testclient import TestClient

        self.get_db = get_db
        tag = secrets.token_hex(4)
        self.T, self.PK = f"kit_accounts_{tag}", f"kit_passkeys_{tag}"
        self.RT = f"kit_resets_{tag}"
        self.run(f"""CREATE TABLE {self.T} (
            id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(255) NOT NULL UNIQUE, {pw_col} VARCHAR(255) NOT NULL,
            {name_col} VARCHAR(255) DEFAULT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'educator',
            is_active TINYINT(1) NOT NULL DEFAULT 1, failed_logins INT NOT NULL DEFAULT 0,
            locked_until DATETIME NULL DEFAULT NULL, last_login_at DATETIME NULL DEFAULT NULL,
            must_change_password TINYINT(1) NOT NULL DEFAULT 0,
            session_epoch INT NOT NULL DEFAULT 0, totp_secret VARCHAR(64) DEFAULT NULL,
            totp_enabled TINYINT(1) NOT NULL DEFAULT 0, totp_backup_codes TEXT,
            educator_view TINYINT(1) NOT NULL DEFAULT 0)
            AUTO_INCREMENT={secrets.randbelow(10 ** 9) + 10 ** 6}""")
        self.run(f"""CREATE TABLE {self.PK} (
            id INT NOT NULL AUTO_INCREMENT PRIMARY KEY, owner_id INT NOT NULL,
            credential_id VARBINARY(1023) NOT NULL UNIQUE, public_key VARBINARY(2048) NOT NULL,
            sign_count BIGINT UNSIGNED NOT NULL DEFAULT 0, name VARCHAR(60) NOT NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            last_used_at DATETIME DEFAULT NULL)""")
        # The two shapes the pilot tools' tables have: a flag, or a timestamp.
        spent_col = (f"{spent} DATETIME NULL DEFAULT NULL" if spent.endswith("_at")
                     else f"{spent} TINYINT(1) NOT NULL DEFAULT 0")
        self.spent = spent
        self.pw_col, self.name_col = pw_col, name_col
        self.run(f"""CREATE TABLE {self.RT} (
            id INT NOT NULL AUTO_INCREMENT PRIMARY KEY, holder_id INT NOT NULL,
            token_hash VARCHAR(255) NOT NULL, expires_at DATETIME NOT NULL, {spent_col})""")

        (tmp_path / "backoffice").mkdir(parents=True, exist_ok=True)
        (tmp_path / "backoffice" / "base.html").write_text(
            "<title>{% block title %}{% endblock %}</title>"
            "<nav>{% if nav_account %}NAV {{ nav_account.email }}{% endif %}</nav>"
            "<main>{% block content %}{% endblock %}</main>{% block scripts %}{% endblock %}")
        # The tool's own entrance pages, as small as they can be.
        (tmp_path / "backoffice" / "login.html").write_text(
            "TOOL SIGN-IN{% if notice %} NOTICE[{{ notice }}]{% endif %}"
            "{% if error %} ERROR[{{ error }}]{% endif %}"
            '<form method="post" action="/backoffice/login">'
            '<input type="hidden" name="csrf_token" value="{{ csrf_token }}">'
            '{% if next %}<input type="hidden" name="next" value="{{ next }}">{% endif %}</form>')
        (tmp_path / "backoffice" / "password_reset.html").write_text(
            "TOOL RESET{% if success %} DONE[{{ message }}]{% endif %}"
            "{% if error %} ERROR[{{ error }}]{% endif %} TOKEN[{{ token }}]"
            '<form method="post" action="/backoffice/password-reset">'
            '<input type="hidden" name="csrf_token" value="{{ csrf_token }}"></form>')
        templates = Jinja2Templates(directory=str(tmp_path))
        templates.env.globals["asset"] = lambda path: path
        kit_mod.install_templates(templates.env)

        self.mails, self.audits, self.renders = [], [], []
        self.csrf_refuses = False
        self.lookup_fails = False
        mail = types.ModuleType(f"kit_test_mail_{tag}")
        for fn in ("send_two_factor_confirmation", "send_email_change_confirm",
                   "send_email_change_notice", "send_password_reset",
                   "send_two_factor_reset_notice"):
            setattr(mail, fn, (lambda name: lambda *a: self.mails.append((name, *a)))(fn))
        sys.modules[mail.__name__] = mail
        self._mail_name = mail.__name__

        def current(request):
            if self.lookup_fails:
                raise RuntimeError("database unreachable")
            raw = request.cookies.get("kit_session", "")
            if ":" not in raw:
                return None
            aid, ep = raw.split(":", 1)
            row = self.row(int(aid))
            live = row if row and str(row["session_epoch"]) == ep and row["is_active"] else None
            # A tool offering the educator view applies it to its lookup (view_as).
            return view_as.apply(live) if view_col else live

        def set_session(resp, aid):
            resp.set_cookie("kit_session", f"{aid}:{self.row(aid)['session_epoch']}")

        def pending(request):
            raw = request.cookies.get("kit_pending")
            row = self.row(int(raw)) if raw else None
            return row if row and row["is_active"] else None

        def render(request, name, context, *, status_code=200, csrf_for=None, preauth=False):
            self.renders.append((name, csrf_for["id"] if csrf_for else None, preauth))
            ctx = {"request": request, **context,
                   "csrf_token": (f"acct-{csrf_for['id']}" if csrf_for
                                  else "pre" if preauth else ""),
                   "nav_account": context.get("account")}
            return templates.TemplateResponse(request, name, ctx, status_code=status_code)

        def csrf_ok(request, token, account):
            if self.csrf_refuses:
                return False
            return token == (f"acct-{account['id']}" if account else "pre")

        def audit(action, **kw):
            self.audits.append((action, kw.get("admin_id"), kw.get("subject"),
                                kw.get("details"), kw.get("admin_email")))

        def not_an_admin(request):
            raise HTTPException(403)

        def transaction(statements):
            conn = self.get_db()
            try:
                cur = conn.cursor()
                for sql, params in statements:
                    cur.execute(sql, params)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

        settings = dict(
            tool_name="Kit Test Tool", secret_key=SECRET,
            base_url=lambda: "https://kit.example", passkey_base_url=lambda: BASE,
            secure_cookies=lambda: True,
            tables=kit_mod.AccountTables(self.one, self.all, self.run, get_db, transaction,
                                         accounts=self.T, passkeys=self.PK,
                                         passkey_owner="owner_id", reset_tokens=self.RT,
                                         reset_token_owner="holder_id",
                                         reset_token_spent=spent, clock=clock,
                                         password_column=pw_col, name_column=name_col,
                                         view_column=view_col),
            current_account=current,
            signed_out=lambda request: RedirectResponse("/backoffice/login", status_code=303),
            pending_account=pending, pending_cookie="kit_pending",
            set_pending_cookie=lambda resp, aid: resp.set_cookie("kit_pending", str(aid)),
            set_session_cookie=set_session, session_cookie="kit_session",
            enrolment_cookie="kit_pending_totp",
            set_enrolment_cookie=lambda resp, s: resp.set_cookie("kit_pending_totp", s,
                                                                 max_age=900),
            render=render, csrf_ok=csrf_ok, not_an_admin=not_an_admin,
            after_two_factor_reset=lambda request, admin: PlainTextResponse(
                f"USERS PAGE for {admin['email']}"),
            audit=audit, bcrypt=bcrypt,
            client_ip=lambda request: "kit-test-client", reset_token_hours=2,
            mail_module=mail.__name__)
        settings.update(adapter)
        self.kit = kit_mod.AccountKit(**settings)
        app = FastAPI()
        self.router = kit_mod.build_account_router(self.kit)
        app.include_router(self.router)

        @app.get("/backoffice/dashboard")
        def dashboard():
            return PlainTextResponse("DASHBOARD")

        @app.get("/backoffice/elsewhere")
        def elsewhere():
            return PlainTextResponse("ELSEWHERE")

        @app.get("/outside")
        def outside():
            return PlainTextResponse("OUTSIDE")

        if gate:
            app.middleware("http")(kit_mod.account_gate(self.kit))
        self.app = app
        self.client = lambda: TestClient(app, base_url=BASE, follow_redirects=False)
        self.reset_limits()

    @staticmethod
    def reset_limits():
        from phronon_common.rate_limit import _shared_window
        for key in ("login:kit-test-client", "pwreset:kit-test-client",
                    "passkey-autofill:kit-test-client"):
            _shared_window.reset(key)

    # the adapter's database functions, and the test's
    def _cursor_call(self, sql, params, how):
        conn = self.get_db()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(sql, params)
            if how == "one":
                return cur.fetchone()
            if how == "all":
                return cur.fetchall()
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def one(self, sql, params=()):
        return self._cursor_call(sql, params, "one")

    def all(self, sql, params=()):
        return self._cursor_call(sql, params, "all")

    def run(self, sql, params=()):
        return self._cursor_call(sql, params, "run")

    def row(self, aid):
        return self.one(f"SELECT * FROM {self.T} WHERE id=%s", (aid,))

    def account(self, role="educator", **cols):
        email = f"kit-{secrets.token_hex(4)}@example.invalid"
        aid = self.run(f"INSERT INTO {self.T} (email, {self.pw_col}, role, {self.name_col}) "
                       f"VALUES (%s, %s, %s, 'Kit Person')",
                       (email, bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(4)).decode(), role))
        for k, v in cols.items():
            self.run(f"UPDATE {self.T} SET {k}=%s WHERE id=%s", (v, aid))
        return self.row(aid)

    def signed_in(self, acc):
        c = self.client()
        c.cookies.set("kit_session", f"{acc['id']}:{self.row(acc['id'])['session_epoch']}")
        return c

    def tokens(self, aid):
        """(spent, live) for each reset link of an account."""
        spent = f"{self.spent} IS NOT NULL" if self.spent.endswith("_at") else self.spent
        return [(int(r["s"]), int(r["live"])) for r in self.all(
            f"SELECT ({spent}) AS s, (expires_at > NOW()) AS live FROM {self.RT} "
            f"WHERE holder_id=%s ORDER BY id", (aid,))]

    def actions(self, aid=None):
        return [a[0] for a in self.audits if aid is None or a[1] == aid]

    def drop(self):
        self.run(f"DROP TABLE {self.RT}")
        self.run(f"DROP TABLE {self.PK}")
        self.run(f"DROP TABLE {self.T}")
        sys.modules.pop(self._mail_name, None)
        self.reset_limits()


@pytest.fixture
def world(test_db, tmp_path):
    made = []

    def build(**adapter):
        w = World(test_db, tmp_path / f"t{len(made)}", **adapter)
        made.append(w)
        return w
    yield build
    for w in made:
        w.drop()


def _tok(acc):
    return f"acct-{acc['id']}"


# the router's shape

def test_the_router_answers_exactly_its_paths(world):
    w = world()
    got = sorted((r.path, m) for r in w.router.routes for m in r.methods)
    expected = sorted(
        [(p, m) for p in ("/backoffice/login", "/backoffice/logout", "/backoffice/password-reset",
                          "/backoffice/verify", "/backoffice/two-factor",
                          "/backoffice/account", "/backoffice/account/email/confirm")
         for m in ("GET", "HEAD")]
        + [(p, "POST") for p in ("/backoffice/login", "/backoffice/logout",
                                 "/backoffice/password-reset",
                                 "/backoffice/users/{user_id}/reset-two-factor")]
        + [(p, "POST") for p in kit_mod.PATHS if p != "/backoffice/account"
           and p not in ("/backoffice/login", "/backoffice/logout", "/backoffice/password-reset",
                         "/backoffice/users/{user_id}/reset-two-factor")])
    assert got == expected
    assert sorted(kit_mod.GET_PATHS) == sorted(p for p, m in expected if m == "GET")
    legacy = world(legacy_password_path="/backoffice/change-password")
    paths = [(r.path, sorted(r.methods)) for r in legacy.router.routes
             if r.path == "/backoffice/change-password"]
    assert sorted(paths) == [("/backoffice/change-password", ["GET", "HEAD"]),
                             ("/backoffice/change-password", ["POST"])]


def test_every_page_answers_head_as_it_answers_get(world):
    """Mail scanners probe a link with HEAD before a person may open it, and
    the address-change confirmation is a mailed link. The tools' own HEAD loop
    runs over app.routes, which on FastAPI 0.139 never reaches an included
    router's routes: before the kit added HEAD itself, each of these was 405."""
    w = world(legacy_password_path="/backoffice/change-password")
    c = w.client()
    for path in ("/backoffice/login", "/backoffice/password-reset",
                 "/backoffice/password-reset?token=x", "/backoffice/verify",
                 "/backoffice/two-factor", "/backoffice/account",
                 "/backoffice/account/email/confirm?token=x", "/backoffice/change-password"):
        get, head = c.get(path), c.head(path)
        assert head.status_code != 405, f"HEAD {path} is refused"
        assert head.status_code == get.status_code, (path, get.status_code, head.status_code)
        assert head.content == b""


# the code prompt

SECRET32 = "JBSWY3DPEHPK3PXP"


def _pending_client(w, acc):
    c = w.client()
    c.cookies.set("kit_pending", str(acc["id"]))
    return c


def test_the_code_prompt_needs_a_pending_login(world):
    w = world()
    c = w.client()
    for r in (c.get("/backoffice/verify"),
              c.post("/backoffice/verify", data={"csrf_token": "pre", "code": "1"})):
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/login"


def test_a_right_code_completes_the_sign_in(world):
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32, failed_logins=3)
    c = _pending_client(w, acc)
    page = c.get("/backoffice/verify")
    assert page.status_code == 200 and "Kit Test Tool" in page.text
    assert w.renders[-1] == ("account_kit/two_factor_verify.html", None, True)
    r = c.post("/backoffice/verify",
               data={"csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    assert "kit_session" in r.headers["set-cookie"] and 'kit_pending=""' in r.headers["set-cookie"]
    row = w.row(acc["id"])
    assert row["failed_logins"] == 0 and row["last_login_at"] is not None
    assert w.audits[-1][0] == "login_success" and w.audits[-1][3] == {"second_factor": True}


def test_a_wrong_code_counts_towards_the_lockout(world):
    """(a) the fleet's lockout, (b) a re-shown form is a 400."""
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32, failed_logins=lockout.MAX_ATTEMPTS - 1)
    r = _pending_client(w, acc).post("/backoffice/verify",
                                     data={"csrf_token": "pre", "code": "000000"})
    assert r.status_code == 400 and "That code is not valid." in r.text
    row = w.row(acc["id"])
    assert row["failed_logins"] == lockout.MAX_ATTEMPTS
    _assert_locked_for(row, lockout.BASE_LOCK_SECONDS)
    assert "login_success" not in w.actions()


def _assert_locked_for(row, seconds):
    """The lock runs `seconds` from now (the column rounds to the second)."""
    from datetime import datetime, timedelta, timezone
    remaining = row["locked_until"] - datetime.now(timezone.utc).replace(tzinfo=None)
    assert timedelta(seconds=seconds - 5) < remaining <= timedelta(seconds=seconds + 1), remaining


def test_a_recovery_code_works_once(world):
    w = world()
    codes = twofactor.generate_backup_codes()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32,
                    totp_backup_codes=json.dumps(twofactor.hash_backup_codes(codes, bcrypt)))
    r = _pending_client(w, acc).post("/backoffice/verify",
                                     data={"csrf_token": "pre", "code": codes[0].lower()})
    assert r.status_code == 303
    assert len(json.loads(w.row(acc["id"])["totp_backup_codes"])) == 9
    r = _pending_client(w, acc).post("/backoffice/verify",
                                     data={"csrf_token": "pre", "code": codes[0]})
    assert r.status_code == 400 and "not valid" in r.text


def test_a_temporary_password_lands_where_the_tool_says(world):
    w = world(must_change_url="/backoffice/change-password")
    acc = w.account(totp_enabled=1, totp_secret=SECRET32, must_change_password=1)
    r = _pending_client(w, acc).post(
        "/backoffice/verify", data={"csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert r.headers["location"] == "/backoffice/change-password"


def test_the_sign_in_stamp_can_come_from_the_tool(world):
    from datetime import datetime
    stamp = datetime(2001, 2, 3, 4, 5, 6)
    w = world(clock=lambda: stamp)
    acc = w.account(totp_enabled=1, totp_secret=SECRET32)
    _pending_client(w, acc).post("/backoffice/verify", data={
        "csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert w.row(acc["id"])["last_login_at"] == stamp


# CSRF: a refusing hook stops every POST before it writes anything

def test_every_post_refuses_when_the_tools_csrf_check_says_no(world):
    w = world(legacy_password_path="/backoffice/change-password")
    acc = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    w.csrf_refuses = True
    before = w.row(acc["id"])
    c = w.signed_in(acc)
    c.cookies.set("kit_pending", str(acc["id"]))
    expect = {
        "/backoffice/login": (400, None),
        "/backoffice/logout": (400, None),
        "/backoffice/password-reset": (400, None),
        f"/backoffice/users/{acc['id']}/reset-two-factor": (400, None),
        "/backoffice/verify": (303, None),
        "/backoffice/two-factor": (400, None),
        "/backoffice/passkeys/options": (400, "Please reload the page and try again."),
        "/backoffice/passkeys": (400, "Please reload the page and try again."),
        "/backoffice/passkeys/1/delete": (400, None),
        "/backoffice/login/passkey/options": (400, "Please reload the page and try again."),
        kit_mod.AUTOFILL_OPTIONS_URL: (400, "Please reload the page and try again."),
        "/backoffice/login/passkey": (400, "Please reload the page and try again."),
        "/backoffice/account/name": (400, None),
        "/backoffice/account/email": (400, None),
        "/backoffice/account/email/confirm": (400, None),
        "/backoffice/account/password": (400, None),
        "/backoffice/change-password": (400, None),
    }
    for path, (status, message) in expect.items():
        r = c.post(path, data={"csrf_token": "x", "code": twofactor.current_code(SECRET32),
                               "action": "disable", "display_name": "Changed",
                               "current_password": PASSWORD, "new_password": "N" * 20,
                               "confirm_password": "N" * 20, "new_email": "x@example.org",
                               "email": acc["email"], "password": PASSWORD})
        assert r.status_code == status, path
        if message:
            assert r.json() == {"error": message}, path
        elif status == 400:
            assert r.json() == {"detail": "Bad CSRF token"}, path
        if path == "/backoffice/verify":
            assert r.headers["location"] == "/backoffice/login"
        assert "set-cookie" not in r.headers, path
    assert w.row(acc["id"]) == before
    assert w.audits == [] and w.mails == [] and w.tokens(acc["id"]) == []
    assert len(expect) == len(kit_mod.PATHS) - 1 + 1      # every POST path, the legacy one too


# setting up the authenticator

def _enrol(w, c, acc, replace=False, password=PASSWORD):
    page = c.get("/backoffice/two-factor" + ("?replace=1" if replace else ""))
    secret = c.cookies.get("kit_pending_totp")
    assert secret
    data = {"csrf_token": _tok(acc), "action": "enable", "code": twofactor.current_code(secret)}
    if replace and password is not None:        # a replacement asks for the password again
        data["current_password"] = password
    return page, c.post("/backoffice/two-factor", data=data)


def test_switching_two_factor_on_replacing_it_and_new_codes(world):
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    page, r = _enrol(w, c, acc)
    assert "max-age=900" in page.headers["set-cookie"].lower()
    assert r.status_code == 200 and r.text.count("<li>") == 10
    assert "data-recovery-codes" in r.text and 'data-recovery-tool="Kit Test Tool"' in r.text
    row = w.row(acc["id"])
    assert row["totp_enabled"] == 1 and len(json.loads(row["totp_backup_codes"])) == 10
    secret = row["totp_secret"]
    r = c.post("/backoffice/two-factor", data={"csrf_token": _tok(acc), "action": "regenerate",
                                               "code": "000000"})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/account?err=bad_code"
    r = c.post("/backoffice/two-factor", data={"csrf_token": _tok(acc), "action": "regenerate",
                                               "code": twofactor.current_code(secret)})
    assert r.status_code == 200 and r.text.count("<li>") == 10
    _page, r = _enrol(w, c, acc, replace=True)
    assert r.status_code == 200
    assert [m[0] for m in w.mails] == ["send_two_factor_confirmation"] * 3
    assert [m[3] for m in w.mails] == ["enabled", "codes_regenerated", "replaced"]
    assert all(m[1] == acc["email"] and m[2] == "https://kit.example/backoffice/account"
               for m in w.mails)
    assert w.actions(acc["id"]) == ["two_factor_enabled", "two_factor_codes_regenerated",
                                    "two_factor_replaced"]


def test_a_wrong_enrolment_code_writes_nothing(world):
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    c.get("/backoffice/two-factor")
    r = c.post("/backoffice/two-factor", data={"csrf_token": _tok(acc), "action": "enable",
                                               "code": "000000"})
    assert r.status_code == 400 and "did not match" in r.text           # (b)
    assert w.row(acc["id"])["totp_enabled"] == 0 and w.mails == []


def test_only_an_educator_may_switch_it_off(world):
    w = world()
    for role, stays in (("educator", 0), ("admin", 1)):
        acc = w.account(role=role, totp_enabled=1, totp_secret=SECRET32)
        r = w.signed_in(acc).post("/backoffice/two-factor",
                                  data={"csrf_token": _tok(acc), "action": "disable",
                                        "current_password": PASSWORD})
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/two-factor"
        assert w.row(acc["id"])["totp_enabled"] == stays, role


# ── FL-129 (1.100.0): a change to HOW an account signs in asks for the password again ──

def _reset_reauth(acc):
    from phronon_common.rate_limit import _shared_window
    _shared_window.reset(f"reauth:{acc['id']}")


def test_an_open_session_alone_cannot_switch_two_factor_off(world):
    """A laptop left signed in was enough until 1.100.0: no password, no code."""
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32)
    _reset_reauth(acc)
    c = w.signed_in(acc)
    for sent in ({}, {"current_password": "not-the-password"}):
        r = c.post("/backoffice/two-factor", data={"csrf_token": _tok(acc), "action": "disable", **sent})
        assert r.status_code == 400 and "not your current password" in r.text
        assert w.row(acc["id"])["totp_enabled"] == 1 and w.row(acc["id"])["totp_secret"] == SECRET32
    assert w.audits[-1][0] == "sign_in_change_refused"
    assert w.audits[-1][3] == {"reason": "wrong_password", "change": "two_factor_off"}
    assert 'name="current_password"' in c.get("/backoffice/two-factor").text


def test_an_open_session_alone_cannot_replace_the_authenticator(world):
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32)
    _reset_reauth(acc)
    c = w.signed_in(acc)
    page, r = _enrol(w, c, acc, replace=True, password=None)
    assert 'name="current_password"' in page.text, "the replacement page does not ask for the password"
    assert r.status_code == 400 and "not your current password" in r.text
    assert w.row(acc["id"])["totp_secret"] == SECRET32, "the second factor moved to another phone"
    assert w.mails == []
    _page, r = _enrol(w, c, acc, replace=True)
    assert r.status_code == 200 and w.row(acc["id"])["totp_secret"] != SECRET32


def test_a_first_authenticator_needs_no_password_again(world):
    """Adding the second step makes the account safer; the open session is enough."""
    w = world()
    acc = w.account()
    page, r = _enrol(w, w.signed_in(acc), acc)
    assert 'name="current_password"' not in page.text
    assert r.status_code == 200 and w.row(acc["id"])["totp_enabled"] == 1


def test_an_open_session_alone_cannot_add_a_passkey(world):
    """A passkey is both factors, so this was the way to turn a borrowed session
    into lasting access."""
    w = world()
    acc = w.account()
    _reset_reauth(acc)
    c = w.signed_in(acc)
    for sent in ({}, {"current_password": "not-the-password"}):
        r = c.post("/backoffice/passkeys/options", data={"csrf_token": _tok(acc), **sent})
        assert r.status_code == 403 and "not your current password" in r.json()["error"]
        assert "passkey_challenge" not in r.headers.get("set-cookie", "")
    assert w.all(f"SELECT id FROM {w.PK}") == []
    assert w.audits[-1][3] == {"reason": "wrong_password", "change": "passkey_added"}
    page = c.get("/backoffice/account").text
    assert "data-passkey-password" in page and 'autocomplete="current-password"' in page


def test_the_password_cannot_be_guessed_through_these_pages(world):
    w = world()
    acc = w.account()
    _reset_reauth(acc)
    c = w.signed_in(acc)
    answers = [c.post("/backoffice/passkeys/options",
                      data={"csrf_token": _tok(acc), "current_password": f"guess-{i}"}).status_code
               for i in range(11)]
    assert answers == [403] * 10 + [429]
    r = c.post("/backoffice/passkeys/options", data={"csrf_token": _tok(acc), "current_password": PASSWORD})
    assert r.status_code == 429, "the right password still worked after ten wrong ones"
    _reset_reauth(acc)


def test_pages_for_nobody_answer_what_the_tool_says(world):
    w = world()
    c = w.client()
    for method, path in (("get", "/backoffice/two-factor"), ("get", "/backoffice/account"),
                         ("post", "/backoffice/two-factor"), ("post", "/backoffice/account/name"),
                         ("post", "/backoffice/account/email"),
                         ("post", "/backoffice/account/password"),
                         ("post", "/backoffice/passkeys/1/delete")):
        r = getattr(c, method)(path)
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/login", path
    for path in ("/backoffice/passkeys/options", "/backoffice/passkeys"):
        r = c.post(path)
        assert r.status_code == 401 and r.json() == {"error": "Please sign in again."}


# passkeys

def _add_passkey(w, c, acc, auth, name="Laptop"):
    opts = c.post("/backoffice/passkeys/options", data={"csrf_token": _tok(acc),
                                                        "current_password": PASSWORD})
    assert opts.status_code == 200, opts.text
    return c.post("/backoffice/passkeys", data={"csrf_token": _tok(acc),
                                                "credential": auth.create(opts.text),
                                                "name": name})


def _passkey_login(w, auth, replay=None, **kw):
    c = w.client()
    opts = c.post("/backoffice/login/passkey/options", data={"csrf_token": "pre"})
    assert opts.status_code == 200, opts.text
    if replay is None:
        c.sent = (c.cookies.get("passkey_challenge"), auth.get(opts.text, **kw))
    else:
        domain = next(k.domain for k in c.cookies.jar if k.name == "passkey_challenge")
        c.cookies.set("passkey_challenge", replay.sent[0], domain=domain, path="/")
        c.sent = replay.sent
    return c, c.post("/backoffice/login/passkey", data={"csrf_token": "pre",
                                                         "credential": c.sent[1]})


def test_a_passkey_is_added_signs_in_alone_and_works_once(world):
    from phronon_common.testing.soft_authenticator import SoftAuthenticator
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32)
    auth = SoftAuthenticator(origin=BASE, counts_signatures=False)
    r = _add_passkey(w, w.signed_in(acc), acc, auth)
    assert r.status_code == 200 and r.json() == {"ok": True}
    rows = w.all(f"SELECT name, owner_id FROM {w.PK}")
    assert rows == [{"name": "Laptop", "owner_id": acc["id"]}]
    assert w.mails[-1][3] == "passkey_added"
    first, r = _passkey_login(w, auth)
    assert r.status_code == 200 and r.json() == {"redirect": "/backoffice/dashboard"}
    assert "kit_session" in r.headers["set-cookie"]
    assert w.audits[-1][0] == "login_success" and w.audits[-1][3] == {"passkey": True}
    # the one-use rule: the same challenge and answer, sent again
    _c, r = _passkey_login(w, auth, replay=first)
    assert r.status_code == 400 and "redirect" not in r.json()
    assert w.audits[-1][3] == {"passkey": True, "challenge_used": True}
    assert w.row(acc["id"])["failed_logins"] == 0      # a replay is not a guess


def test_a_refused_passkey_counts_and_a_locked_account_is_refused(world):
    from phronon_common.testing.soft_authenticator import SoftAuthenticator
    w = world()
    acc = w.account()
    auth = SoftAuthenticator(origin=BASE)
    _add_passkey(w, w.signed_in(acc), acc, auth)
    _c, r = _passkey_login(w, auth, tamper=True)
    assert r.status_code == 400 and w.row(acc["id"])["failed_logins"] == 1
    w.run(f"UPDATE {w.T} SET locked_until=DATE_ADD(UTC_TIMESTAMP(), INTERVAL 5 MINUTE) "
          f"WHERE id=%s", (acc["id"],))
    # Locked by wrong passwords: a passkey that does not verify is told so and
    # counts no further; the account's own passkey still signs in (1.100.0,
    # FL-129), or anyone who knows the address could keep its holder out.
    _c, r = _passkey_login(w, auth, tamper=True)
    assert r.status_code == 429 and r.json() == {"error": lockout.LOCKED_MESSAGE}
    assert w.audits[-1][0] == "login_locked" and w.row(acc["id"])["failed_logins"] == 1
    w.reset_limits()        # the five-a-minute limit on sign-in attempts is another test's subject
    _c, r = _passkey_login(w, auth)
    assert r.status_code == 200 and r.json() == {"redirect": "/backoffice/dashboard"}
    assert w.audits[-1][0] == "login_success" and w.audits[-1][3] == {"passkey": True}


def test_passkey_sign_in_is_limited_to_five_a_minute(world):
    """(c) The passkey has the password form's budget, five a minute."""
    w = world()
    c = w.client()
    codes = [c.post("/backoffice/login/passkey/options", data={"csrf_token": "pre"}).status_code
             for _ in range(6)]
    assert codes == [200] * 5 + [429]
    r = c.post("/backoffice/login/passkey", data={"csrf_token": "pre", "credential": "{}"})
    assert r.status_code == 429 and r.json() == {"error": "Too many sign-in attempts. Wait a minute."}


# the passkey in the e-mail field's autofill (1.83.0, 10 October 2026)

def test_a_passkey_picked_from_the_autofill_signs_in(world):
    """The autofill challenge is the sign-in challenge: the kit's own sign-in
    route accepts the answer."""
    from phronon_common.testing.soft_authenticator import SoftAuthenticator
    w = world()
    acc = w.account()
    auth = SoftAuthenticator(origin=BASE)
    _add_passkey(w, w.signed_in(acc), acc, auth)
    c = w.client()
    opts = c.post(kit_mod.AUTOFILL_OPTIONS_URL, data={"csrf_token": "pre"})
    assert opts.status_code == 200 and opts.json()["challenge"]
    r = c.post("/backoffice/login/passkey", data={"csrf_token": "pre",
                                                   "credential": auth.get(opts.text)})
    assert r.status_code == 200 and r.json() == {"redirect": "/backoffice/dashboard"}


def test_the_autofill_offer_leaves_the_password_its_five_tries(world):
    """Every page view asks for an autofill challenge, on a budget of its own:
    on the shared one the password form would have lost a try per view."""
    w = world()
    acc = w.account()
    c = w.client()
    codes = [c.post(kit_mod.AUTOFILL_OPTIONS_URL, data={"csrf_token": "pre"}).status_code
             for _ in range(kit_mod.AUTOFILL_LIMIT[0] + 1)]
    assert codes == [200] * kit_mod.AUTOFILL_LIMIT[0] + [429]
    assert _sign_in(w, acc["email"], PASSWORD).status_code == 303


def test_the_autofill_route_checks_the_token(world):
    w = world()                     # the adapter takes only "pre" before sign-in
    r = w.client().post(kit_mod.AUTOFILL_OPTIONS_URL, data={"csrf_token": "forged"})
    assert r.status_code == 400 and "passkey_challenge" not in r.headers.get("set-cookie", "")


def test_a_passkey_is_removed_by_its_owner_only(world):
    from phronon_common.testing.soft_authenticator import SoftAuthenticator
    w = world()
    owner, other = w.account(), w.account()
    _add_passkey(w, w.signed_in(owner), owner, SoftAuthenticator(origin=BASE))
    pid = w.one(f"SELECT id FROM {w.PK}")["id"]
    r = w.signed_in(other).post(f"/backoffice/passkeys/{pid}/delete",
                                data={"csrf_token": _tok(other)})
    assert r.headers["location"] == "/backoffice/account" and w.one(f"SELECT id FROM {w.PK}")
    r = w.signed_in(owner).post(f"/backoffice/passkeys/{pid}/delete",
                                data={"csrf_token": _tok(owner)})
    assert r.headers["location"] == "/backoffice/account?msg=passkey_removed"
    assert not w.one(f"SELECT id FROM {w.PK}")
    assert w.actions(owner["id"])[-1] == "passkey_removed"


# the Manage account page

def test_the_page_renders_the_row_and_only_keyed_texts(world):
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    r = c.get("/backoffice/account?msg=name_saved&err=<b>x</b>")
    assert r.status_code == 200 and f"NAV {acc['email']}" in r.text
    assert "Your name has been updated." in r.text and "<b>x</b>" not in r.text
    assert w.renders[-1] == ("account_kit/account.html", acc["id"], False)
    assert 'name="new_email"' in r.text and "/backoffice/two-factor" in r.text


def test_a_temporary_password_hides_the_rest_and_the_handlers_refuse(world):
    """The handlers refuse on their own, gate or no gate."""
    w = world(gate=False)
    acc = w.account(must_change_password=1)
    c = w.signed_in(acc)
    page = c.get("/backoffice/account").text
    assert 'name="new_email"' not in page and 'name="new_password"' in page
    for path in ("/backoffice/account/name", "/backoffice/account/email"):
        r = c.post(path, data={"csrf_token": _tok(acc), "display_name": "x",
                               "current_password": PASSWORD, "new_email": "a@b.cd"})
        assert r.headers["location"] == "/backoffice/account?err=password_needed"
    for path in ("/backoffice/passkeys/options", "/backoffice/passkeys"):
        r = c.post(path, data={"csrf_token": _tok(acc)})
        assert r.status_code == 403 and r.json() == {"error": "Set a new password first."}


@pytest.mark.parametrize("layout", [
    kit_mod.AccountPageLayout(back_link_while_must_change=True, section_wrapper=False,
                              password_tools=True),
    kit_mod.AccountPageLayout(back_link_while_must_change=False, section_wrapper=True,
                              password_tools=False)], ids=["mm-like", "db-like"])
def test_each_layout_choice_changes_what_it_names(world, layout):
    w = world(layout=layout)
    page = w.signed_in(w.account(must_change_password=1)).get("/backoffice/account").text
    assert ("← Dashboard" in page) is layout.back_link_while_must_change
    assert ('<div class="bo-account">' in page) is layout.section_wrapper
    assert ("pw-generate" in page) is layout.password_tools
    assert ("users-password.js" in page) is layout.password_tools
    plain = w.signed_in(w.account()).get("/backoffice/account").text
    assert "← Dashboard" in plain


def test_changing_the_name(world):
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    r = c.post("/backoffice/account/name", data={"csrf_token": _tok(acc), "display_name": " "})
    assert r.status_code == 400 and "Enter a name." in r.text            # (b)
    r = c.post("/backoffice/account/name", data={"csrf_token": _tok(acc),
                                                 "display_name": "New\nName\x07"})
    assert r.headers["location"] == "/backoffice/account?msg=name_saved"
    assert w.row(acc["id"])["display_name"] == "NewName"
    assert w.actions(acc["id"]) == ["account_name_changed"]


def test_an_address_change_is_proved_by_the_new_mailbox(world):
    w = world()
    acc, other = w.account(), w.account()
    c = w.signed_in(acc)

    def ask(new, password=PASSWORD):
        return c.post("/backoffice/account/email", data={
            "csrf_token": _tok(acc), "new_email": new, "current_password": password})

    r = ask("new@example.org", password="wrong")
    assert r.headers["location"] == "/backoffice/account?err=wrong_password"
    assert w.audits[-1][0] == "email_change_refused"
    r = ask("not an address")
    assert r.status_code == 400 and "does not look like" in r.text
    w2 = world()
    acc2 = w2.account()
    other2 = w2.account()
    c2 = w2.signed_in(acc2)
    r = c2.post("/backoffice/account/email", data={
        "csrf_token": _tok(acc2), "new_email": other2["email"], "current_password": PASSWORD})
    assert r.headers["location"] == "/backoffice/account?err=email_taken"
    new = f"moved-{secrets.token_hex(3)}@example.invalid"
    r = c2.post("/backoffice/account/email", data={
        "csrf_token": _tok(acc2), "new_email": new.upper(), "current_password": PASSWORD})
    assert r.headers["location"] == "/backoffice/account?msg=email_sent"
    assert w2.row(acc2["id"])["email"] == acc2["email"]           # nothing written yet
    confirm, notice = w2.mails
    assert confirm[0] == "send_email_change_confirm" and confirm[1] == new
    assert confirm[2].startswith("https://kit.example/backoffice/account/email/confirm?token=")
    assert notice == ("send_email_change_notice", acc2["email"], new)
    token = confirm[2].split("token=", 1)[1]
    anon = w2.client()
    page = anon.get(f"/backoffice/account/email/confirm?token={token}")
    assert page.status_code == 200 and new in page.text and acc2["email"] in page.text
    assert w2.renders[-1] == ("account_kit/account_confirm_email.html", None, True)
    assert w2.row(acc2["id"])["email"] == acc2["email"]           # opening writes nothing
    r = anon.post("/backoffice/account/email/confirm", data={"csrf_token": "pre", "token": token})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login?msg=email_changed"
    assert 'kit_session=""' in r.headers["set-cookie"]
    row = w2.row(acc2["id"])
    assert row["email"] == new and row["session_epoch"] == acc2["session_epoch"] + 1
    assert w2.audits[-1][0] == "email_changed" and w2.audits[-1][3] == {"from": acc2["email"]}
    r = anon.post("/backoffice/account/email/confirm", data={"csrf_token": "pre", "token": token})
    assert r.status_code == 400 and "expired" in r.text            # the link is spent (b)
    r = anon.get(f"/backoffice/account/email/confirm?token={token}")
    assert r.status_code == 400 and "expired" in r.text
    assert w.row(other["id"])["email"] == other["email"]


def test_address_change_requests_are_limited_per_account(world):
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    statuses = [c.post("/backoffice/account/email", data={
        "csrf_token": _tok(acc), "new_email": f"x{i}@example.org",
        "current_password": PASSWORD}).headers["location"] for i in range(4)]
    assert statuses[:3] == ["/backoffice/account?msg=email_sent"] * 3
    assert statuses[3] == "/backoffice/account?err=too_many"


def test_changing_the_password(world):
    w = world()
    acc = w.account(must_change_password=1)
    c = w.signed_in(acc)

    def change(current, new, confirm):
        return c.post("/backoffice/account/password", data={
            "csrf_token": _tok(acc), "current_password": current,
            "new_password": new, "confirm_password": confirm})

    r = change("wrong", "N" * 20, "N" * 20)
    assert r.status_code == 200 and "Current password is incorrect." in r.text
    r = change(PASSWORD, "short", "short")
    assert r.status_code == 200 and "at least" in r.text
    r = change(PASSWORD, "N" * 20, "M" * 20)
    assert "New passwords do not match." in r.text
    r = change(PASSWORD, PASSWORD, PASSWORD)
    assert "must differ" in r.text
    assert w.row(acc["id"])["session_epoch"] == 0
    r = change(PASSWORD, "N" * 20, "N" * 20)
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    row = w.row(acc["id"])
    assert row["must_change_password"] == 0 and row["session_epoch"] == 1
    assert bcrypt.checkpw(b"N" * 20, row["password_hash"].encode())
    assert f"kit_session={acc['id']}:1" in r.headers["set-cookie"]
    assert w.actions(acc["id"]) == ["password_changed"]


def test_required_password_fields_are_the_tools_choice(world):
    w = world(password_form_required=("current_password", "new_password"))
    acc = w.account()
    r = w.signed_in(acc).post("/backoffice/account/password", data={"csrf_token": _tok(acc)})
    assert r.status_code == 422
    assert [e["loc"][-1] for e in r.json()["detail"]] == ["current_password", "new_password"]
    w = world()
    acc = w.account()
    r = w.signed_in(acc).post("/backoffice/account/password", data={"csrf_token": _tok(acc)})
    assert r.status_code == 200 and "Current password is incorrect." in r.text


def test_the_old_password_address_still_answers(world):
    w = world(legacy_password_path="/backoffice/change-password")
    acc = w.account()
    c = w.signed_in(acc)
    r = c.get("/backoffice/change-password")
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/account"
    r = c.post("/backoffice/change-password", data={
        "csrf_token": _tok(acc), "current_password": PASSWORD,
        "new_password": "N" * 20, "confirm_password": "N" * 20})
    assert r.status_code == 303 and w.row(acc["id"])["session_epoch"] == 1


# ── signing in with a password ───────────────────────────────────────────────

def _sign_in(w, email, password, c=None, token="pre"):
    return (c or w.client()).post("/backoffice/login", data={
        "csrf_token": token, "email": email, "password": password})


def test_an_empty_field_gets_the_page_back_and_counts_nothing(world):
    """Owner, 10 October 2026: only an e-mail, then "Log in", answered
    FastAPI's raw 422 JSON. Now the sign-in page comes back with a sentence,
    nothing is looked up and nothing counts against the account."""
    w = world()
    acc = w.account()
    for email, password in ((acc["email"], ""), ("", PASSWORD), ("", "")):
        r = w.client().post("/backoffice/login", data={
            "csrf_token": "pre", "email": email, "password": password})
        assert r.status_code == 400, r.text[:200]
        assert kit_mod.SIGN_IN_INCOMPLETE in r.text
    r = w.client().post("/backoffice/login", data={"csrf_token": "pre", "email": acc["email"]})
    assert r.status_code == 400 and kit_mod.SIGN_IN_INCOMPLETE in r.text
    assert w.row(acc["id"])["failed_logins"] == 0


def test_the_sign_in_page_is_the_tools_own_with_keyed_texts_only(world):
    w = world()
    c = w.client()
    r = c.get("/backoffice/login")
    assert r.status_code == 200 and r.text.startswith("TOOL SIGN-IN")
    assert w.renders[-1] == ("backoffice/login.html", None, True)       # a pre-sign-in token
    assert 'value="pre"' in r.text
    r = c.get("/backoffice/login?msg=email_changed&err=wrong_password")
    assert "NOTICE[Your e-mail address has been changed. Please sign in again.]" in r.text
    assert "ERROR[That is not your current password.]" in r.text
    r = c.get("/backoffice/login?msg=<b>x</b>&err=anything")
    assert "NOTICE" not in r.text and "ERROR" not in r.text and "<b>x</b>" not in r.text


def test_signed_in_already_goes_to_the_dashboard_with_the_tools_status(world):
    for status in (303, 307):
        w = world(signed_in_redirect_status=status)
        r = w.signed_in(w.account()).get("/backoffice/login")
        assert r.status_code == status and r.headers["location"] == "/backoffice/dashboard"


def test_the_sign_in_page_renders_during_an_outage_and_drops_only_dead_cookies(world):
    asked = []

    def dead(request):
        asked.append(request.cookies.get("kit_session"))
        return True
    w = world(drop_dead_session_cookie=dead)
    acc = w.account()
    c = w.signed_in(acc)
    w.lookup_fails = True                    # the database is down
    r = c.get("/backoffice/login")
    assert r.status_code == 200 and r.text.startswith("TOOL SIGN-IN")
    assert "set-cookie" not in r.headers and asked == []      # an outage signs nobody out
    w.lookup_fails = False
    w.run(f"UPDATE {w.T} SET session_epoch=session_epoch+1 WHERE id=%s", (acc["id"],))
    r = c.get("/backoffice/login")
    assert r.status_code == 200 and 'kit_session=""' in r.headers["set-cookie"]
    assert asked == [f"{acc['id']}:0"]
    r = w.client().get("/backoffice/login")                   # no cookie: nothing to ask
    assert "set-cookie" not in r.headers and len(asked) == 1
    plain = world()                          # the default leaves a dead cookie alone
    c = plain.client()
    c.cookies.set("kit_session", "1:0")
    assert "set-cookie" not in c.get("/backoffice/login").headers


def test_a_right_password_signs_in(world):
    w = world(must_change_url="/backoffice/change-password")
    acc = w.account(failed_logins=3)
    r = _sign_in(w, "  " + acc["email"].upper() + " ", PASSWORD)
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    assert f"kit_session={acc['id']}:0" in r.headers["set-cookie"]
    row = w.row(acc["id"])
    assert row["failed_logins"] == 0 and row["last_login_at"] is not None
    assert w.audits[-1][:2] == ("login_success", acc["id"])
    temp = w.account(must_change_password=1)
    r = _sign_in(w, temp["email"], PASSWORD)
    assert r.headers["location"] == "/backoffice/change-password"


def test_a_right_password_with_an_authenticator_owes_the_code(world):
    """The password alone completes nothing: no session, no sign-in stamp, and
    the failure count stays. Until 5 October 2026 a right password cleared the
    count, so someone holding the password could re-enter it between code
    guesses and never reach the lock."""
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32, failed_logins=3)
    r = _sign_in(w, acc["email"], PASSWORD)
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/verify"
    assert r.headers["set-cookie"].startswith(f"kit_pending={acc['id']}")
    assert "kit_session" not in r.headers["set-cookie"]
    assert w.actions() == []                 # the sign-in is not complete yet
    row = w.row(acc["id"])
    assert row["last_login_at"] is None and row["failed_logins"] == 3
    # The right code completes it, and only then is the count cleared.
    c = _pending_client(w, acc)
    r = c.post("/backoffice/verify", data={"csrf_token": "pre",
                                            "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    row = w.row(acc["id"])
    assert row["last_login_at"] is not None and row["failed_logins"] == 0


def test_a_wrong_password_unknown_address_or_deactivated_account_hear_the_same(world):
    """(c) One answer for all three, and (a) only a real account counts."""
    w = world()
    acc = w.account()
    gone = w.account(is_active=0)
    for email, password in ((acc["email"], "wrong"), ("nobody@example.invalid", PASSWORD),
                            (gone["email"], PASSWORD), (gone["email"], "wrong")):
        r = _sign_in(w, email, password)
        assert r.status_code == 200 and "ERROR[Invalid email or password.]" in r.text, email
        assert "set-cookie" not in r.headers
    w.reset_limits()
    assert w.row(acc["id"])["failed_logins"] == 1
    assert w.row(gone["id"])["failed_logins"] == 0 and w.row(gone["id"])["last_login_at"] is None
    assert w.audits == [("login_failed", acc["id"], None, None, acc["email"])]


def test_five_wrong_passwords_lock_by_the_fleets_policy(world):
    """(a) phronon_common.lockout: one minute after five, doubling."""
    w = world()
    acc = w.account()
    for _ in range(lockout.MAX_ATTEMPTS):
        _sign_in(w, acc["email"], "wrong")
    w.reset_limits()
    row = w.row(acc["id"])
    assert row["failed_logins"] == lockout.MAX_ATTEMPTS
    _assert_locked_for(row, lockout.BASE_LOCK_SECONDS)


def test_a_locked_account_is_refused_before_its_password_is_checked(world):
    """(c) 429, the lock message, and nothing counted: guessing during the
    lock learns nothing and does not extend it."""
    w = world()
    acc = w.account(failed_logins=7)
    w.run(f"UPDATE {w.T} SET locked_until=DATE_ADD(UTC_TIMESTAMP(), INTERVAL 5 MINUTE) "
          f"WHERE id=%s", (acc["id"],))
    before = w.row(acc["id"])
    for password in (PASSWORD, "wrong"):
        r = _sign_in(w, acc["email"], password)
        assert r.status_code == 429 and f"ERROR[{lockout.LOCKED_MESSAGE}]" in r.text
        assert "set-cookie" not in r.headers
    assert w.row(acc["id"]) == before
    assert w.actions(acc["id"]) == ["login_locked", "login_locked"]
    w.run(f"UPDATE {w.T} SET locked_until=NULL WHERE id=%s", (acc["id"],))
    assert _sign_in(w, acc["email"], PASSWORD).status_code == 303


def test_sign_in_is_limited_to_five_a_minute_shared_with_passkeys(world):
    """(c) Five attempts a minute per address, one budget for both doors."""
    w = world()
    acc = w.account()
    codes = [_sign_in(w, "nobody@example.invalid", "x").status_code for _ in range(5)]
    assert codes == [200] * 5
    r = _sign_in(w, acc["email"], PASSWORD)
    assert r.status_code == 429 and r.json() == {"detail": "Too many login attempts"}
    assert w.row(acc["id"])["last_login_at"] is None
    r = w.client().post("/backoffice/login/passkey/options", data={"csrf_token": "pre"})
    assert r.status_code == 429
    w.reset_limits()
    for _ in range(5):
        w.client().post("/backoffice/login/passkey/options", data={"csrf_token": "pre"})
    assert _sign_in(w, acc["email"], PASSWORD).status_code == 429


def test_the_csrf_field_is_required_where_the_tool_declared_it(world):
    w = world(csrf_field_required=True)
    acc = w.account()
    c = w.signed_in(acc)
    for path, data in (("/backoffice/login", {"email": acc["email"], "password": PASSWORD}),
                       ("/backoffice/logout", {}),
                       ("/backoffice/password-reset", {"email": acc["email"]}),
                       ("/backoffice/account/password", {"current_password": PASSWORD,
                                                         "new_password": "N" * 20})):
        r = c.post(path, data=data)
        assert r.status_code == 422, path
        assert [e["loc"][-1] for e in r.json()["detail"]] == ["csrf_token"], path
    w2 = world()
    acc2 = w2.account()
    c2 = w2.signed_in(acc2)
    for path, data in (("/backoffice/login", {"email": acc2["email"], "password": PASSWORD}),
                       ("/backoffice/logout", {}),
                       ("/backoffice/password-reset", {"email": acc2["email"]})):
        r = c2.post(path, data=data)
        assert r.status_code == 400 and r.json() == {"detail": "Bad CSRF token"}, path


# ── signing out ──────────────────────────────────────────────────────────────

def test_signing_out_needs_a_session_and_its_own_token(world):
    """(e) Otherwise any page on the web could sign a person out."""
    w = world()
    acc, other = w.account(), w.account()
    c = w.signed_in(acc)
    r = w.client().post("/backoffice/logout", data={"csrf_token": "pre"})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login"
    assert "set-cookie" not in r.headers                       # the tool's signed-out answer
    r = c.post("/backoffice/logout", data={"csrf_token": _tok(other)})
    assert r.status_code == 400 and "set-cookie" not in r.headers
    r = c.post("/backoffice/logout", data={"csrf_token": _tok(acc)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login"
    cleared = r.headers.get_list("set-cookie")
    # The session, and anything the next person at this computer could take
    # over: a half-finished sign-in and an unconfirmed authenticator secret.
    for name in ("kit_session", "kit_pending", "kit_pending_totp"):
        assert any(h.startswith(f'{name}=""') for h in cleared), (name, cleared)


def test_a_link_to_sign_out_offers_the_button_and_signs_nobody_out(world):
    """FL-090 (a): an old tab or a bookmark sent a GET and got a bare 405."""
    w = world()
    acc = w.account()
    c = w.signed_in(acc)
    r = c.get("/backoffice/logout")
    assert r.status_code == 200 and "Sign out" in r.text
    form = r.text.split('action="/backoffice/logout"')[1].split("</form>")[0]
    assert 'method="post"' in r.text.split('action="/backoffice/logout"')[0].rsplit("<form", 1)[1]
    assert f'value="{_tok(acc)}"' in form
    assert "set-cookie" not in r.headers and w.row(acc["id"])["session_epoch"] == 0
    assert c.head("/backoffice/logout").status_code == 200
    gone = w.client().get("/backoffice/logout")
    assert gone.status_code == 303 and gone.headers["location"] == "/backoffice/login"


# ── the password-reset links ─────────────────────────────────────────────────

def _reset(w, c=None, **data):
    data.setdefault("csrf_token", "pre")
    return (c or w.client()).post("/backoffice/password-reset", data=data)


def test_the_reset_pages_are_the_tools_own(world):
    w = world()
    r = w.client().get("/backoffice/password-reset?token=abc")
    assert r.status_code == 200 and r.text.startswith("TOOL RESET") and "TOKEN[abc]" in r.text
    assert w.renders[-1] == ("backoffice/password_reset.html", None, True)


@pytest.mark.parametrize("spent", ["used", "used_at"])
@pytest.mark.parametrize("own_clock", [False, True], ids=["db-clock", "tool-clock"])
def test_a_reset_link_is_mailed_and_sets_the_password_once(world, spent, own_clock):
    from datetime import datetime, timezone
    w = world(spent=spent, clock=(lambda: datetime.now(timezone.utc)) if own_clock else None,
              reset_token_hours=3)
    acc = w.account(must_change_password=1, failed_logins=7)
    w.run(f"UPDATE {w.T} SET locked_until=DATE_ADD(UTC_TIMESTAMP(), INTERVAL 5 MINUTE) "
          f"WHERE id=%s", (acc["id"],))
    r = _reset(w, email="  " + acc["email"].upper())
    assert r.status_code == 200 and "DONE[If that email is registered" in r.text
    (name, to, url), = w.mails
    assert name == "send_password_reset" and to == acc["email"]
    assert url.startswith("https://kit.example/backoffice/password-reset?token=")
    raw = url.split("token=", 1)[1]
    stored = w.one(f"SELECT token_hash, TIMESTAMPDIFF(MINUTE, NOW(), expires_at) AS m "
                   f"FROM {w.RT} WHERE holder_id=%s", (acc["id"],))
    assert stored["token_hash"] == kit_mod.reset_token_hash(raw) and raw not in str(stored)
    if not own_clock:
        assert 170 <= stored["m"] <= 180                      # three hours on the database clock
    assert w.audits == [("password_reset_requested", None, None, None, acc["email"])]
    second = _reset(w, email=acc["email"])
    assert second.status_code == 200 and len(w.mails) == 2 and w.tokens(acc["id"]) == [(0, 1)] * 2
    r = _reset(w, token=raw, new_password="short")
    assert r.status_code == 200 and "ERROR[" in r.text and f"TOKEN[{raw}]" in r.text
    new = "A-brand-new-passphrase-1"
    r = _reset(w, token=raw, new_password=new)
    assert r.status_code == 200 and "DONE[Password updated. You can now log in.]" in r.text
    row = w.row(acc["id"])
    assert bcrypt.checkpw(new.encode(), row["password_hash"].encode())
    assert row["must_change_password"] == 0 and row["session_epoch"] == 1
    # (d) a reset does not lift the lockout: it runs out on its own
    assert row["failed_logins"] == 7 and row["locked_until"] is not None
    assert w.tokens(acc["id"]) == [(1, 1), (1, 1)]           # every link is spent
    assert w.audits[-1] == ("password_reset_completed", acc["id"], None, None, None)
    r = _reset(w, token=raw, new_password=new + "x")
    assert r.status_code == 200 and "ERROR[Token is invalid or expired.]" in r.text


def test_a_link_minted_elsewhere_works_and_an_expired_one_does_not(world):
    """The administrators' own "send a reset link" buttons, and links mailed
    before the kit, store the same hash."""
    w = world()
    acc = w.account()
    for raw, minutes in (("expired-token", -1), ("older-token", 60)):
        w.run(f"INSERT INTO {w.RT} (holder_id, token_hash, expires_at) "
              f"VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s MINUTE))",
              (acc["id"], hashlib.sha256(raw.encode()).hexdigest()[:32], minutes))
    r = _reset(w, token="expired-token", new_password="Another-passphrase-1")
    assert "ERROR[Token is invalid or expired.]" in r.text
    r = _reset(w, token="older-token", new_password="Another-passphrase-1")
    assert "DONE[Password updated" in r.text


def test_a_deactivated_or_unknown_address_gets_no_link_and_the_same_answer(world):
    """(d)"""
    w = world()
    gone = w.account(is_active=0)
    for email in (gone["email"], "nobody@example.invalid"):
        r = _reset(w, email=email)
        assert r.status_code == 200 and "DONE[If that email is registered" in r.text
    assert w.mails == [] and w.audits == [] and w.tokens(gone["id"]) == []


def test_a_request_that_is_neither_step_is_a_400(world):
    """(d)"""
    w = world()
    acc = w.account()
    for data in ({}, {"token": "abc"}, {"new_password": "Another-passphrase-1"},
                 {"email": acc["email"], "token": "abc"}):
        r = _reset(w, **data)
        assert r.status_code == 400 and r.json() == {"detail": "Invalid request"}, data
        w.reset_limits()
    assert w.mails == [] and w.tokens(acc["id"]) == []


def test_reset_requests_are_limited_per_address(world):
    """(d) five per five minutes: each one can send a mail."""
    w = world()
    codes = [_reset(w, email="nobody@example.invalid").status_code for _ in range(6)]
    assert codes == [200] * 5 + [429]


# ── the gate ─────────────────────────────────────────────────────────────────

def test_a_temporary_password_holds_the_account_to_the_password_form(world):
    w = world(must_change_url="/backoffice/change-password",
              legacy_password_path="/backoffice/change-password")
    c = w.signed_in(w.account(must_change_password=1))
    for path in ("/backoffice/dashboard", "/backoffice/elsewhere", "/backoffice",
                 "/backoffice/two-factor"):
        r = c.get(path)
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/change-password", path
    for path in ("/backoffice/account", "/backoffice/change-password", "/backoffice/login",
                 "/backoffice/password-reset", "/backoffice/verify", "/outside"):
        r = c.get(path)
        assert r.headers.get("location") != "/backoffice/change-password", path
    assert c.get("/outside").text == "OUTSIDE"


def test_the_enrolment_page_can_stay_open_during_a_temporary_password(world):
    w = world(must_change_allows_two_factor=True)
    c = w.signed_in(w.account(role="admin", must_change_password=1))
    assert c.get("/backoffice/two-factor").status_code == 200
    assert c.get("/backoffice/dashboard").headers["location"] == "/backoffice/account"


def test_an_administrator_without_an_authenticator_may_only_enrol(world):
    w = world()
    admin = w.account(role="admin")
    c = w.signed_in(admin)
    for path in ("/backoffice/dashboard", "/backoffice/elsewhere", "/backoffice"):
        r = c.get(path)
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/two-factor", path
    r = c.post("/backoffice/passkeys/options", data={"csrf_token": _tok(admin)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/two-factor"
    for path in ("/backoffice/two-factor", "/backoffice/login", "/backoffice/password-reset",
                 "/backoffice/verify", "/outside"):
        assert c.get(path).headers.get("location") != "/backoffice/two-factor", path
    # educators are never forced, and an enrolled administrator is through
    assert w.signed_in(w.account()).get("/backoffice/dashboard").text == "DASHBOARD"
    enrolled = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    assert w.signed_in(enrolled).get("/backoffice/dashboard").text == "DASHBOARD"


def test_an_administrator_held_at_enrolment_can_sign_out(world):
    """The forced setup page was a dead end: the gate allows sign-out, but
    sign-out is a POST and the page offered no form (7 October 2026)."""
    w = world()
    admin = w.account(role="admin")
    c = w.signed_in(admin)
    page = c.get("/backoffice/two-factor")
    assert page.status_code == 200 and 'action="/backoffice/logout"' in page.text
    assert f'value="{_tok(admin)}"' in page.text.split('action="/backoffice/logout"')[1]
    r = c.post("/backoffice/logout", data={"csrf_token": _tok(admin)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login"
    assert any(h.startswith('kit_session=""') for h in r.headers.get_list("set-cookie"))
    optional = w.signed_in(w.account()).get("/backoffice/two-factor")
    assert 'action="/backoffice/logout"' not in optional.text, "the nav has it there"


def test_the_enrolment_gate_covers_the_account_page(world):
    """MM-007 / DB-007: the account page was on the must-change list, and the
    enrolment check never ran for it, so an administrator without an
    authenticator could change their name and address. Red before the fix."""
    w = world(legacy_password_path="/backoffice/change-password")
    admin = w.account(role="admin")
    c = w.signed_in(admin)
    for method, path in (("get", "/backoffice/account"), ("get", "/backoffice/change-password"),
                         ("post", "/backoffice/account/name"),
                         ("post", "/backoffice/account/email"),
                         ("post", "/backoffice/account/password"),
                         ("post", "/backoffice/change-password")):
        r = getattr(c, method)(path, **({"data": {"csrf_token": _tok(admin),
                                                  "display_name": "Sneaky"}}
                                        if method == "post" else {}))
        assert r.status_code == 303 and r.headers["location"] == "/backoffice/two-factor", path
    assert w.row(admin["id"])["display_name"] == "Kit Person" and w.audits == []
    # A temporary password AND no authenticator: the password form first (no
    # redirect loop between the two gates), then enrolment.
    both = w.account(role="admin", must_change_password=1)
    c = w.signed_in(both)
    assert c.get("/backoffice/account").status_code == 200
    assert c.get("/backoffice/dashboard").headers["location"] == "/backoffice/account"
    r = c.post("/backoffice/account/password", data={
        "csrf_token": _tok(both), "current_password": PASSWORD, "new_password": "N" * 20,
        "confirm_password": "N" * 20})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    assert r.cookies.get("kit_session") == f"{both['id']}:1"
    c.cookies.set("kit_session", f"{both['id']}:1")
    assert c.get("/backoffice/dashboard").headers["location"] == "/backoffice/two-factor"
    assert c.get("/backoffice/account").headers["location"] == "/backoffice/two-factor"


def test_the_gate_asks_whom_the_tool_says_and_refuses_when_it_cannot(world, caplog):
    asked = []

    def gate_row(request):
        asked.append(request.url.path)
        return {"must_change_password": 1}
    w = world(gate_account=gate_row)
    r = w.client().get("/backoffice/elsewhere")                # nobody signed in at all
    assert r.headers["location"] == "/backoffice/account" and asked == ["/backoffice/elsewhere"]

    # Deny by default (27 October 2026): a lookup that fails is a refusal,
    # with the traceback in the tool's log; until then the request went on.
    def broken(request):
        raise RuntimeError("database unreachable")
    w = world(gate_account=broken)
    with caplog.at_level("ERROR"):
        r = w.client().get("/backoffice/elsewhere")
    assert r.status_code == 503 and "Temporarily unavailable" in r.text and "ELSEWHERE" not in r.text
    assert r.headers["retry-after"] == "30" and r.headers["cache-control"] == "no-store"
    assert any("could not be looked up for /backoffice/elsewhere" in rec.getMessage() and rec.exc_info
               for rec in caplog.records)
    w = world()
    w.lookup_fails = True
    assert w.client().get("/backoffice/elsewhere").status_code == 503


def test_a_lookup_that_fails_once_never_lets_a_restriction_slip(world):
    """The sequence the review named: the gate's lookup fails, the page's own
    would succeed. The page checks who is signed in, not the restrictions,
    so the gate must not hand the request on."""
    calls = []

    def flaky(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            raise RuntimeError("database hiccup")
        return {"must_change_password": 1, "role": "admin", "totp_enabled": 0}
    w = world(gate_account=flaky)
    c = w.client()
    first = c.get("/backoffice/elsewhere")
    assert first.status_code == 503 and "ELSEWHERE" not in first.text
    second = c.get("/backoffice/elsewhere")
    assert second.status_code == 303 and second.headers["location"] == "/backoffice/account"


def test_paths_open_under_both_restrictions_need_no_lookup(world):
    # Sign-in, sign-out and the reset links answer whatever the account says,
    # so they are not asked about, and the login page outlives an outage.
    asked = []

    def broken(request):
        asked.append(request.url.path)
        raise RuntimeError("database unreachable")
    w = world(gate_account=broken)
    r = w.client().get("/backoffice/login")
    assert r.status_code == 200 and r.text.startswith("TOOL SIGN-IN") and asked == []


def test_the_gate_looks_up_in_a_worker_thread(world):
    # The lookup is a blocking database call; on the event loop it would stall
    # every other request the worker serves.
    import threading
    seen = []

    def who(request):
        seen.append(threading.current_thread() is threading.main_thread())
        return None
    w = world(gate_account=who)
    assert w.client().get("/backoffice/elsewhere").text == "ELSEWHERE"
    assert seen == [False]


# ── an administrator resets another account's two-factor ─────────────────────

def test_an_administrator_resets_another_accounts_two_factor(world):
    w = world()
    admin = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    target = w.account(totp_enabled=1, totp_secret=SECRET32, totp_backup_codes="[]")
    plain = w.account()
    c = w.signed_in(admin)
    target_session = w.signed_in(target)
    assert target_session.get("/backoffice/account").status_code == 200
    r = c.post(f"/backoffice/users/{plain['id']}/reset-two-factor",
               data={"csrf_token": _tok(admin)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/users"
    r = c.post("/backoffice/users/999999999/reset-two-factor", data={"csrf_token": _tok(admin)})
    assert r.headers["location"] == "/backoffice/users"
    assert w.audits == [] and w.mails == []
    r = c.post(f"/backoffice/users/{target['id']}/reset-two-factor",
               data={"csrf_token": _tok(admin)})
    assert r.status_code == 200 and r.text == f"USERS PAGE for {admin['email']}"
    row = w.row(target["id"])
    assert (row["totp_enabled"], row["totp_secret"], row["totp_backup_codes"]) == (0, None, None)
    assert row["session_epoch"] == 1
    assert target_session.get("/backoffice/account").status_code == 303    # signed out everywhere
    assert w.audits == [("two_factor_reset_by_admin", admin["id"], str(target["id"]),
                         {"email": target["email"]}, admin["email"])]
    assert w.mails == [("send_two_factor_reset_notice", target["email"],
                        "https://kit.example/backoffice/account")]


def test_only_a_signed_in_administrator_may_reset_two_factor(world):
    w = world()
    target = w.account(totp_enabled=1, totp_secret=SECRET32)
    r = w.client().post(f"/backoffice/users/{target['id']}/reset-two-factor",
                        data={"csrf_token": "pre"})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login"
    educator = w.account()
    r = w.signed_in(educator).post(f"/backoffice/users/{target['id']}/reset-two-factor",
                                   data={"csrf_token": _tok(educator)})
    assert r.status_code == 403                               # the tool's not_an_admin
    assert w.row(target["id"])["totp_enabled"] == 1 and w.audits == []


# ── found in the review of 5 October 2026 ───────────────────────────────────

def test_the_code_prompt_refuses_a_locked_account(world):
    """(a) holds at the code prompt: a locked account's code is not checked,
    and the right one does not sign it in."""
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32, failed_logins=5)
    w.run(f"UPDATE {w.T} SET locked_until=DATE_ADD(UTC_TIMESTAMP(), INTERVAL 5 MINUTE) "
          f"WHERE id=%s", (acc["id"],))
    c = _pending_client(w, acc)
    r = c.get("/backoffice/verify")
    assert r.status_code == 429 and "temporarily locked" in r.text
    r = c.post("/backoffice/verify", data={"csrf_token": "pre",
                                           "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 429 and "kit_session" not in r.headers.get("set-cookie", "")
    assert w.row(acc["id"])["failed_logins"] == 5           # not counted further
    assert w.actions(acc["id"]) == ["login_locked", "login_locked"]


def test_wrong_codes_lock_the_account_and_the_budget_is_per_account(world):
    """Five wrong codes lock; the guesses are budgeted per ACCOUNT, so somebody
    else signing in from the same address is not refused."""
    w = world()
    a = w.account(totp_enabled=1, totp_secret=SECRET32)
    b = w.account(totp_enabled=1, totp_secret=SECRET32)
    ca = _pending_client(w, a)
    codes = [ca.post("/backoffice/verify", data={"csrf_token": "pre", "code": "000000"}).status_code
             for _ in range(6)]
    assert codes == [400] * 5 + [429]
    assert w.row(a["id"])["locked_until"] is not None
    r = _pending_client(w, b).post("/backoffice/verify", data={
        "csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"


def test_failures_sent_at_once_each_count(world):
    """One atomic increment per failure. Read, add one and write back let
    parallel failures all read the same count, so a batch counted as one."""
    import threading
    w = world()
    acc = w.account()
    n = 4                                  # under the sign-in budget of 5 a minute
    gate = threading.Barrier(n)
    codes = []

    def attempt():
        c = w.client()
        gate.wait()
        codes.append(_sign_in(w, acc["email"], "wrong-password", c=c).status_code)

    threads = [threading.Thread(target=attempt) for _ in range(n)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert codes == [200] * n
    assert w.row(acc["id"])["failed_logins"] == n


def test_an_unknown_address_costs_a_bcrypt_check_like_a_wrong_password(world):
    """(c) says the same thing to both; the time it takes must not differ by a
    whole bcrypt round either."""
    checks = []

    class CountingBcrypt:
        gensalt = staticmethod(bcrypt.gensalt)
        hashpw = staticmethod(bcrypt.hashpw)

        @staticmethod
        def checkpw(pw, hashed):
            checks.append(1)
            return bcrypt.checkpw(pw, hashed)

    w = world(bcrypt=CountingBcrypt)
    gone = w.account(is_active=0)
    for email in ("nobody@example.invalid", gone["email"]):
        r = _sign_in(w, email, "whatever-password")
        assert r.status_code == 200 and "Invalid email or password." in r.text
    assert len(checks) == 2


def test_a_reset_link_spent_while_its_password_was_hashed_sets_nothing(world):
    """Two requests with the same link both pass the first look-up; the
    conditional UPDATE that spends the link decides which one sets a password.
    Here the other request wins while this one is hashing."""
    spy = {}

    class RacingBcrypt:
        gensalt = staticmethod(bcrypt.gensalt)
        checkpw = staticmethod(bcrypt.checkpw)

        @staticmethod
        def hashpw(pw, salt):
            spy["on_hash"]()
            return bcrypt.hashpw(pw, salt)

    w = world(bcrypt=RacingBcrypt)
    acc = w.account()
    before = w.row(acc["id"])["password_hash"]
    raw = "raced-token"
    w.run(f"INSERT INTO {w.RT} (holder_id, token_hash, expires_at) "
          f"VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 60 MINUTE))",
          (acc["id"], kit_mod.reset_token_hash(raw)))
    spent = f"{w.spent}=NOW()" if w.spent.endswith("_at") else f"{w.spent}=1"
    spy["on_hash"] = lambda: w.run(f"UPDATE {w.RT} SET {spent} WHERE holder_id=%s", (acc["id"],))
    r = _reset(w, token=raw, new_password="A-brand-new-passphrase-1")
    assert "ERROR[Token is invalid or expired.]" in r.text
    assert w.row(acc["id"])["password_hash"] == before
    assert "password_reset_completed" not in w.actions()


def test_a_link_mailed_before_deactivation_sets_nothing(world):
    """(d) An account deactivated after its link was mailed gets no password."""
    w = world()
    acc = w.account()
    before = w.row(acc["id"])["password_hash"]
    raw = "before-deactivation"
    w.run(f"INSERT INTO {w.RT} (holder_id, token_hash, expires_at) "
          f"VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 60 MINUTE))",
          (acc["id"], kit_mod.reset_token_hash(raw)))
    w.run(f"UPDATE {w.T} SET is_active=0 WHERE id=%s", (acc["id"],))
    r = _reset(w, token=raw, new_password="A-brand-new-passphrase-1")
    assert "ERROR[Token is invalid or expired.]" in r.text
    assert w.row(acc["id"])["password_hash"] == before


def test_the_gate_opens_exact_paths_and_paths_below_them_only():
    opens = kit_mod._opens
    open_paths = kit_mod.MUST_CHANGE_OPEN
    assert opens("/backoffice/account", open_paths)
    assert opens("/backoffice/account/password", open_paths)
    assert opens("/backoffice/login/passkey", open_paths)
    for path in ("/backoffice/accounts", "/backoffice/account-export",
                 "/backoffice/login-as", "/backoffice/verify2"):
        assert not opens(path, open_paths), path


# ── the request reaches the cookie helpers (FL-090 (c), 25 October 2026) ────

def test_a_tool_that_asks_gets_the_request_in_every_cookie_helper(world):
    """Controversy Generator and Polarity Profiler decide the Secure flag per
    request. With `cookie_setters_take_request` the kit hands each helper the
    request it is answering, so neither needs its own bridge any more."""
    seen = []
    holder = {}

    def secure(request):
        seen.append(("secure", request.url.path))
        return request.url.scheme == "https"

    def set_pending(resp, aid, request):
        seen.append(("pending", request.url.path))
        resp.set_cookie("kit_pending", str(aid), secure=secure(request))

    def set_session(resp, aid, request):
        seen.append(("session", request.url.path))
        resp.set_cookie("kit_session", f"{aid}:{holder['w'].row(aid)['session_epoch']}",
                        secure=secure(request))

    def set_enrolment(resp, secret, request):
        seen.append(("enrolment", request.url.path))
        resp.set_cookie("kit_pending_totp", secret, max_age=900, secure=secure(request))

    w = holder["w"] = world(cookie_setters_take_request=True, secure_cookies=secure,
                            set_pending_cookie=set_pending, set_session_cookie=set_session,
                            set_enrolment_cookie=set_enrolment)
    plain = w.account()
    r = _sign_in(w, plain["email"], PASSWORD)
    assert r.status_code == 303 and "kit_session" in r.headers["set-cookie"]
    assert "secure" in r.headers["set-cookie"].lower()
    assert ("session", "/backoffice/login") in seen
    coded = w.account(totp_enabled=1, totp_secret=SECRET32)
    r = _sign_in(w, coded["email"], PASSWORD)
    assert r.headers["location"] == "/backoffice/verify" and ("pending", "/backoffice/login") in seen
    c = _pending_client(w, coded)
    r = c.post("/backoffice/verify", data={"csrf_token": "pre",
                                            "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 303 and ("session", "/backoffice/verify") in seen
    c = w.client()
    c.cookies.set("kit_session", f"{plain['id']}:0")
    r = c.get("/backoffice/two-factor")
    assert r.status_code == 200 and ("enrolment", "/backoffice/two-factor") in seen
    # The passkey challenge cookie follows the same request: Secure over
    # https, not over plain http.
    from fastapi.testclient import TestClient
    for base, want in ((BASE, True), ("http://testserver", False)):
        c = TestClient(w.app, base_url=base, follow_redirects=False)
        r = c.post("/backoffice/login/passkey/options", data={"csrf_token": "pre"})
        assert r.status_code == 200, r.text
        assert ("secure" in r.headers["set-cookie"].lower()) is want, base
    assert ("secure", "/backoffice/login/passkey/options") in seen


def test_without_the_flag_the_helpers_keep_their_shape(world):
    """The default: (response, id), (response, secret) and () -> bool, as every
    other tool's adapter has them. A request argument would be a TypeError."""
    w = world(secure_cookies=lambda: True)
    acc = w.account()
    assert _sign_in(w, acc["email"], PASSWORD).status_code == 303


# ── the adapter's shape (1.78.0: phase 1's shape is gone, TO DO FL-083) ─────

def test_an_adapter_names_every_field_the_routes_need(world):
    import dataclasses
    w = world()
    values = {f.name: getattr(w.kit, f.name) for f in dataclasses.fields(w.kit)}
    for name in ("set_pending_cookie", "not_an_admin", "after_two_factor_reset"):
        with pytest.raises(TypeError, match=name):
            kit_mod.AccountKit(**{k: v for k, v in values.items() if k != name})
    tables = {f.name: getattr(w.kit.tables, f.name) for f in dataclasses.fields(w.kit.tables)}
    with pytest.raises(TypeError, match="transaction"):
        kit_mod.AccountTables(**{k: v for k, v in tables.items() if k != "transaction"})
    for gone in ("register_failure", "error_status", "login_rate_limit",
                 "password_change_checks_confirmation", "sign_in_page_shows_messages"):
        with pytest.raises(TypeError, match=gone):
            dataclasses.replace(w.kit, **{gone: None})


def test_the_route_list_is_the_whole_kit():
    from phronon_common.testing import account_kit as contract
    assert contract.kit_routes() == contract.kit_routes(sign_in=True)
    assert ("/backoffice/login", "POST") in contract.kit_routes()
    with pytest.raises(ValueError, match="account_kit_v1"):
        contract.kit_routes(sign_in=False)


# ── the 6 October 2026 adopters' data (FL-083 (a)) ───────────────────────────

def test_the_password_and_name_columns_are_the_tools(world):
    w = world(pw_col="pw_hash", name_col="name")
    acc = w.account()
    r = _sign_in(w, acc["email"], PASSWORD)
    assert r.status_code == 303
    c = w.signed_in(acc)
    assert "Kit Person" in c.get("/backoffice/account").text
    c.post("/backoffice/account/name", data={"csrf_token": _tok(acc), "display_name": "Renamed"})
    assert w.row(acc["id"])["name"] == "Renamed"
    before = w.row(acc["id"])["pw_hash"]
    new = "Another-passphrase-2026!"
    r = c.post("/backoffice/account/password", data={
        "csrf_token": _tok(acc), "current_password": PASSWORD,
        "new_password": new, "confirm_password": new})
    assert r.status_code == 303 and w.row(acc["id"])["pw_hash"] != before


def test_a_hash_the_kit_cannot_read_is_a_refusal_and_the_tool_may_read_it(world):
    w = world()
    acc = w.account()
    w.run(f"UPDATE {w.T} SET password_hash=%s WHERE id=%s", ("pbkdf2:sha256:600000$x$y", acc["id"]))
    r = _sign_in(w, acc["email"], PASSWORD)
    assert r.status_code == 200 and "ERROR[" in r.text, "a refusal, never a 500"
    w2 = world(verify_password=lambda pw, stored: stored == "legacy:" + pw)
    acc2 = w2.account()
    w2.run(f"UPDATE {w2.T} SET password_hash=%s WHERE id=%s", ("legacy:" + PASSWORD, acc2["id"]))
    assert _sign_in(w2, acc2["email"], PASSWORD).status_code == 303


def test_stripped_passwords_still_sign_in_with_the_blank(world):
    w = world(strip_passwords=True)
    acc = w.account()
    assert _sign_in(w, acc["email"], PASSWORD + "  ").status_code == 303
    assert _sign_in(world(), acc["email"], PASSWORD + "  ").status_code == 200


def test_a_stripped_password_meets_the_policy_without_its_blanks(world):
    """The policy judged the typed value and the stripped one was stored, so
    ten characters and two blanks passed a twelve-character rule (7 October)."""
    w = world(strip_passwords=True)
    acc = w.account()
    c = w.signed_in(acc)
    padded = "  " + "Nn9-" * 2 + "xy" + "  "          # 10 characters inside the blanks
    r = c.post("/backoffice/account/password", data={
        "csrf_token": _tok(acc), "current_password": PASSWORD,
        "new_password": padded, "confirm_password": padded.strip()})
    assert r.status_code == 200 and "at least" in r.text
    _reset(w, email=acc["email"])
    raw = w.mails[-1][2].split("token=", 1)[1]
    r = _reset(w, token=raw, new_password=padded)
    assert "ERROR[" in r.text and w.tokens(acc["id"]) == [(0, 1)]
    good = "  A-brand-new-passphrase-1 "
    r = c.post("/backoffice/account/password", data={
        "csrf_token": _tok(acc), "current_password": PASSWORD,
        "new_password": good, "confirm_password": good.strip()})
    assert r.status_code == 303
    assert _sign_in(w, acc["email"], good.strip()).status_code == 303


def test_an_admin_role_in_capitals_may_reset_another_accounts_two_factor(world):
    w = world()
    admin = w.account(role="ADMIN", totp_enabled=1, totp_secret=SECRET32)
    target = w.account(totp_enabled=1, totp_secret=SECRET32)
    c = w.signed_in(admin)
    r = c.post(f"/backoffice/users/{target['id']}/reset-two-factor", data={"csrf_token": _tok(admin)})
    assert r.status_code == 200 and r.text.startswith("USERS PAGE")
    assert not w.row(target["id"])["totp_enabled"]
    assert w.mails[-1][0] == "send_two_factor_reset_notice" and w.mails[-1][1] == target["email"]


def test_the_gate_guards_the_tools_own_prefixes(world):
    w = world()
    acc = w.account(must_change_password=1)
    assert w.signed_in(acc).get("/outside").status_code == 200
    w2 = world(gated_prefixes=("/backoffice", "/outside"))
    acc2 = w2.account(must_change_password=1)
    r = w2.signed_in(acc2).get("/outside")
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/account"


def test_a_reset_link_stored_as_the_full_hash_still_works(world):
    import hashlib
    w = world()
    acc = w.account()
    raw = secrets.token_urlsafe(32)
    w.run(f"INSERT INTO {w.RT} (holder_id, token_hash, expires_at) "
          f"VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 1 HOUR))",
          (acc["id"], hashlib.sha256(raw.encode()).hexdigest()))
    new = "Fresh-passphrase-2026!"
    r = _reset(w, token=raw, new_password=new)
    assert "DONE[" in r.text, r.text
    assert bcrypt.checkpw(new.encode(), w.row(acc["id"])["password_hash"].encode())


def test_a_reset_mail_that_fails_still_records_the_request_and_answers_the_same(world):
    w = world()
    acc = w.account()

    def boom(*a):
        raise RuntimeError("mail server down")

    setattr(sys.modules[w._mail_name], "send_password_reset", boom)
    known = _reset(w, email=acc["email"])
    unknown = _reset(w, email="nobody@example.invalid")
    assert known.status_code == unknown.status_code == 200 and known.text == unknown.text
    assert "password_reset_requested" in w.actions()


# ── a refused form (1.112.0): the switch, and the sign-in page's two notes ────

@pytest.mark.parametrize("msg, text", [("signed_out", "Your sign-in had ended, so nothing was changed"),
                                       ("form_expired", "That page was open too long")])
def test_the_sign_in_page_explains_a_refused_form(world, msg, text):
    w = world()
    r = w.client().get(f"/backoffice/login?msg={msg}")
    assert r.status_code == 200 and f"NOTICE[{text}" in r.text


def test_a_refused_kit_form_is_the_bare_400_without_the_switch(world):
    w = world()
    acc = w.account()
    r = w.signed_in(acc).post("/backoffice/account/name", data={"csrf_token": "old", "display_name": "X"})
    assert r.status_code == 400 and w.row(acc["id"])["display_name"] == "Kit Person"


def test_with_the_switch_a_refused_kit_form_is_explained(world):
    from phronon_common import csrf
    w = world(explain_refusals=True)
    csrf.install_refusal_handler(w.app, lambda request: w.kit.current_account(request) is not None)
    acc = w.account()
    r = w.signed_in(acc).post("/backoffice/account/name", data={"csrf_token": "old", "display_name": "X"})
    assert r.status_code == 403 and "Nothing was changed." in r.text
    assert w.row(acc["id"])["display_name"] == "Kit Person"
    r = w.client().post("/backoffice/login", data={"csrf_token": "old", "email": acc["email"],
                                                   "password": PASSWORD})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login?msg=form_expired"


def test_with_the_switch_a_signed_out_form_reaching_the_kit_gets_the_note(world):
    """Where the kit, not a middleware, notices that nobody is signed in: a
    form goes to the sign-in page with the note; a page that is only read gets
    the tool's own answer, as before."""
    w = world(explain_refusals=True)
    c = w.client()
    r = c.post("/backoffice/account/name", data={"csrf_token": "pre", "display_name": "X"})
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/login?msg=signed_out"
    plain = world()
    r = plain.client().post("/backoffice/account/name", data={"csrf_token": "pre", "display_name": "X"})
    assert r.headers.get("location") != "/backoffice/login?msg=signed_out"
    assert w.client().get("/backoffice/account").headers.get("location") == \
        plain.client().get("/backoffice/account").headers.get("location")


# ── returning to the page asked for (owner, 3 December 2026) ─────────────────
# The hub's dashboard links each session to /backoffice/login?next=<its page>.

SESSION_PAGE = "/backoffice/sessions/42"
REFUSED_RETURNS = ("https://elsewhere.example/backoffice/x", "//elsewhere.example/backoffice/x",
                   "/backoffice//elsewhere.example", "/backoffice/../admin", "/admin/sessions/4",
                   "/backoffice/x?y=1", "/backoffice/x#y", "/backoffice/x\\y", "backoffice/x",
                   "/backoffice/", "/backoffice/login", "/backoffice/logout", "/backoffice/verify",
                   "/backoffice/" + "a" * 201, "/backoffice/x\ny", "")


@pytest.mark.parametrize("value", REFUSED_RETURNS)
def test_only_a_page_of_the_backoffice_is_a_return_address(value):
    assert kit_mod.return_path(value) is None


def test_a_page_of_the_backoffice_is_kept_as_it_is():
    for value in (SESSION_PAGE, "/backoffice/sessions/RETNEZ", "/backoffice/results/LEGL6L",
                  "/backoffice/sessions/AB-12/results", "/backoffice/sessions/a_b"):
        assert kit_mod.return_path(value) == value


def test_the_sign_in_page_carries_the_return_address_and_drops_a_foreign_one(world):
    w = world()
    r = w.client().get(f"/backoffice/login?next={SESSION_PAGE}")
    assert f'name="next" value="{SESSION_PAGE}"' in r.text
    for value in ("https://elsewhere.example/", "/backoffice//x", "/backoffice/x?y=1"):
        r = w.client().get("/backoffice/login", params={"next": value})
        assert r.status_code == 200 and 'name="next"' not in r.text


def test_a_signed_in_browser_goes_straight_to_the_page_asked_for(world):
    w = world()
    c = w.signed_in(w.account())
    r = c.get(f"/backoffice/login?next={SESSION_PAGE}")
    assert r.headers["location"] == SESSION_PAGE
    r = c.get("/backoffice/login?next=https://elsewhere.example/")
    assert r.headers["location"] == "/backoffice/dashboard"


def test_a_password_sign_in_lands_on_the_page_asked_for(world):
    w = world()
    acc = w.account()
    r = w.client().post("/backoffice/login", data={
        "csrf_token": "pre", "email": acc["email"], "password": PASSWORD, "next": SESSION_PAGE})
    assert r.status_code == 303 and r.headers["location"] == SESSION_PAGE
    r = w.client().post("/backoffice/login", data={
        "csrf_token": "pre", "email": acc["email"], "password": PASSWORD,
        "next": "https://elsewhere.example/"})
    assert r.headers["location"] == "/backoffice/dashboard"


def test_a_wrong_password_keeps_the_return_address_on_the_form(world):
    w = world()
    acc = w.account()
    r = w.client().post("/backoffice/login", data={
        "csrf_token": "pre", "email": acc["email"], "password": "wrong", "next": SESSION_PAGE})
    assert f'name="next" value="{SESSION_PAGE}"' in r.text


def test_a_temporary_password_still_comes_first(world):
    w = world()
    acc = w.account(must_change_password=1)
    r = w.client().post("/backoffice/login", data={
        "csrf_token": "pre", "email": acc["email"], "password": PASSWORD, "next": SESSION_PAGE})
    assert r.headers["location"] != SESSION_PAGE


def test_the_return_address_passes_through_the_code_prompt(world):
    w = world()
    acc = w.account(totp_enabled=1, totp_secret=SECRET32)
    c = w.client()
    r = c.post("/backoffice/login", data={
        "csrf_token": "pre", "email": acc["email"], "password": PASSWORD, "next": SESSION_PAGE})
    assert r.headers["location"] == f"/backoffice/verify?next={SESSION_PAGE}"
    r = c.post(r.headers["location"],
               data={"csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert r.status_code == 303 and r.headers["location"] == SESSION_PAGE
    c = _pending_client(w, acc)
    r = c.post("/backoffice/verify?next=https://elsewhere.example/",
               data={"csrf_token": "pre", "code": twofactor.current_code(SECRET32)})
    assert r.headers["location"] == "/backoffice/dashboard"


def test_a_passkey_sign_in_returns_to_the_page_asked_for(world):
    from phronon_common.testing.soft_authenticator import SoftAuthenticator
    w = world()
    for sent, lands in ((SESSION_PAGE, SESSION_PAGE),
                        ("https://elsewhere.example/", "/backoffice/dashboard")):
        acc = w.account()      # one passkey each: a second sign-in in the same second is a replay
        auth = SoftAuthenticator(origin=BASE, counts_signatures=False)
        assert _add_passkey(w, w.signed_in(acc), acc, auth).status_code == 200
        c = w.client()
        opts = c.post("/backoffice/login/passkey/options", data={"csrf_token": "pre"})
        r = c.post("/backoffice/login/passkey", data={
            "csrf_token": "pre", "credential": auth.get(opts.text), "next": sent})
        assert r.status_code == 200 and r.json() == {"redirect": lands}, (sent, r.text)


# ── an administrator's educator view (owner, 4 December 2026; 1.130.0) ──────

@pytest.mark.parametrize("role, educator", [("admin", "educator"), ("ADMIN", "EDUCATOR")])
def test_educator_view_turns_an_administrator_into_an_educator(role, educator):
    row = {"id": 1, "role": role, "educator_view": 1}
    seen = view_as.apply(row)
    assert seen["role"] == educator and seen["educator_view"] is True
    assert view_as.real_role(seen) == role
    assert view_as.apply({**row, "educator_view": 0}) == {**row, "educator_view": 0}
    plain = {"id": 2, "role": educator.lower(), "educator_view": 1}
    assert view_as.apply(plain) == plain and view_as.apply(None) is None


def test_a_tool_without_the_column_has_no_switch(world):
    w = world()
    assert view_as.SWITCH_URL not in {r.path for r in w.router.routes}
    acc = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    assert w.signed_in(acc).post(view_as.SWITCH_URL, data={"csrf_token": _tok(acc),
                                                           "view": "educator"}).status_code == 404


def _switch(w, acc, view, token=None):
    return w.signed_in(acc).post(view_as.SWITCH_URL, data={
        "csrf_token": token if token is not None else _tok(acc), "view": view})


def test_an_administrator_switches_to_educator_view_and_back(world):
    w = world(view_col="educator_view")
    acc = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    r = _switch(w, acc, "educator")
    assert r.status_code == 303 and r.headers["location"] == "/backoffice/dashboard"
    assert w.row(acc["id"])["educator_view"] == 1
    r = _switch(w, acc, "admin")
    assert r.status_code == 303 and w.row(acc["id"])["educator_view"] == 0


def test_only_an_administrator_has_the_switch(world):
    w = world(view_col="educator_view")
    edu = w.account(role="educator")
    assert _switch(w, edu, "educator").status_code == 403
    assert w.row(edu["id"])["educator_view"] == 0
    adm = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32)
    assert _switch(w, adm, "educator", token="acct-0").status_code == 400   # not its token
    assert _switch(w, adm, "everything").status_code == 403
    assert w.row(adm["id"])["educator_view"] == 0
    signed_out = w.client().post(view_as.SWITCH_URL, data={"csrf_token": "pre",
                                                           "view": "educator"})
    assert signed_out.status_code == 303 and signed_out.headers["location"] == "/backoffice/login"


def test_the_view_outlasts_signing_out_and_in(world):
    """Owner, 4 December 2026: the view an administrator chose stays after
    signing out and in again, until switched back."""
    w = world(view_col="educator_view")
    acc = w.account(role="admin", totp_enabled=0, educator_view=1)
    c = w.client()
    r = c.post("/backoffice/login", data={"csrf_token": "pre", "email": acc["email"],
                                          "password": PASSWORD})
    assert r.status_code == 303
    assert w.row(acc["id"])["educator_view"] == 1


def test_two_factor_stays_required_of_an_administrator_in_educator_view(world):
    w = world(view_col="educator_view")
    acc = w.account(role="admin", totp_enabled=1, totp_secret=SECRET32, educator_view=1)
    r = w.signed_in(acc).post("/backoffice/two-factor",
                              data={"csrf_token": _tok(acc), "action": "disable",
                                    "current_password": PASSWORD})
    assert r.status_code == 303
    assert w.row(acc["id"])["totp_enabled"] == 1
    # And the administrator can still switch back from there.
    assert _switch(w, acc, "admin").status_code == 303
    assert w.row(acc["id"])["educator_view"] == 0


def test_the_navigation_switch_names_the_other_view():
    # StrictUndefined, as Controversy Generator renders: a row without
    # `real_role` or `educator_view` must not break the bar.
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(kit_mod.TEMPLATE_DIR)),
                             undefined=jinja2.StrictUndefined)
    macro = env.get_template("view_switch.html").module.view_switch
    admin = str(macro({"role": "admin"}, "tok"))
    assert 'action="/backoffice/view"' in admin and 'value="educator"' in admin
    assert "Switch to educator view" in admin and 'value="tok"' in admin
    viewing = str(macro(view_as.apply({"role": "ADMIN", "educator_view": 1}), "tok"))
    assert "Switch to admin view" in viewing and 'value="admin"' in viewing
    assert str(macro({"role": "educator"}, "tok")).strip() == ""
    assert str(macro(None, "tok")).strip() == ""
