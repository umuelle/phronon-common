"""An administrator's educator view, seen from a tool's own pages
(phronon_common.view_as, owner 4 December 2026).

The kit's suite drives the switch itself (tests/test_account_kit.py). What
only a tool's own suite can show is that the tool applies the view: its
navigation bar offers the switch and turns the educators' colour, its
dashboard then lists only the account's own sessions, without the column
naming each session's educator, its administrator's pages refuse, and
"Switch to admin view" brings all of it back.

Each tool calls `assert_the_educator_view` from its own tests with a browser
signed in as an administrator, and a session of ANOTHER educator that the
administrator's dashboard lists.
"""
from __future__ import annotations

import re
from typing import Any, Callable

from phronon_common.view_as import SWITCH_URL

DASHBOARD = "/backoffice/dashboard"
ADMIN_BAR = "bo-nav--admin"
TO_EDUCATOR = "Switch to educator view"
TO_ADMIN = "Switch to admin view"
#: The column naming each session's educator, on an administrator's dashboard.
EDUCATOR_COLUMN = ">Educator</th>"


#: The authenticator secret of the accounts `make_account` creates: the kit's
#: gate holds an administrator without one at the enrolment page.
TOTP_SECRET = "JBSWY3DPEHPK3PXP"  # pragma: allowlist secret (test value)


def make_account(kit: Any, role: str, email: str) -> int:
    """An account in the tool's own table, with two-factor set up; its id.
    `role` in the tool's own spelling ('admin' or 'ADMIN')."""
    t = kit.tables
    t.execute(f"INSERT INTO {t.accounts} (email, {t.password_column}, {t.name_column}, role, "
              f"totp_enabled, totp_secret) VALUES (%s, %s, %s, %s, 1, %s)",
              (email, "not-a-hash", "Educator view test", role, TOTP_SECRET))
    row = t.query_one(f"SELECT id FROM {t.accounts} WHERE email=%s", (email,))
    assert row, f"{email} was not stored"
    return int(row["id"])


def read_view(kit: Any, account_id: int) -> Any:
    t = kit.tables
    row = t.query_one(f"SELECT {t.view_column} AS v FROM {t.accounts} WHERE id=%s",
                      (account_id,))
    return row["v"] if row else None


def signed_in(app: Any, kit: Any, account_id: int, base_url: str = "https://testserver") -> Any:
    """A browser holding the session cookie the tool's own sign-in would set."""
    from fastapi.testclient import TestClient
    from starlette.requests import Request
    from starlette.responses import Response

    resp = Response()
    if kit.cookie_setters_take_request:
        scope = {"type": "http", "method": "GET", "path": "/", "headers": [],
                 "scheme": "https", "server": ("testserver", 443), "query_string": b""}
        kit.set_session_cookie(resp, account_id, Request(scope))
    else:
        kit.set_session_cookie(resp, account_id)
    client = TestClient(app, base_url=base_url)
    for header, value in resp.raw_headers:
        if header.decode().lower() == "set-cookie":
            name, _, rest = value.decode().partition("=")
            client.cookies.set(name, rest.split(";", 1)[0])
    assert kit.session_cookie in client.cookies, "the tool's setter set no session cookie"
    return client


def _switch_token(html: str) -> str:
    form = re.search(r'<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(SWITCH_URL),
                     html, re.S)
    assert form, "the navigation bar has no view switch"
    token = re.search(r'name="csrf_token" value="([^"]*)"', form.group(1))
    assert token, "the view switch carries no CSRF token"
    return token.group(1)


def _dashboard(client: Any) -> str:
    r = client.get(DASHBOARD, follow_redirects=False)
    assert r.status_code == 200, f"the dashboard answered {r.status_code}: {r.text[:200]}"
    return str(r.text)


def assert_the_educator_view(client: Any, *, read_view: Callable[[], Any],
                             others_session: str, admin_page: str) -> None:
    """`client`: a browser signed in as an administrator (follow_redirects
    may be on or off). `read_view()`: the account's educator_view column, read
    from the database. `others_session`: text the dashboard shows only for
    another educator's session (its title). `admin_page`: an address only an
    administrator may open (the Users page)."""
    page = _dashboard(client)
    assert ADMIN_BAR in page and TO_EDUCATOR in page, "an administrator's bar is not the admin one"
    assert others_session in page, "an administrator does not see another educator's session"
    assert EDUCATOR_COLUMN in page, "an administrator's dashboard does not name each educator"
    assert client.get(admin_page, follow_redirects=False).status_code == 200, (
        f"{admin_page} is not an administrator's page")

    r = client.post(SWITCH_URL, data={"csrf_token": _switch_token(page), "view": "educator"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == DASHBOARD, (r.status_code,
                                                                          r.headers)
    assert int(read_view()) == 1, "the switch did not store educator view"

    page = _dashboard(client)
    assert ADMIN_BAR not in page, "educator view still shows the administrator's bar"
    assert TO_ADMIN in page and TO_EDUCATOR not in page, "educator view offers no way back"
    assert others_session not in page, "educator view lists another educator's session"
    assert EDUCATOR_COLUMN not in page, "educator view shows the administrator's Educator column"
    refused = client.get(admin_page, follow_redirects=False)
    assert refused.status_code != 200, f"educator view opened {admin_page}"

    r = client.post(SWITCH_URL, data={"csrf_token": _switch_token(page), "view": "admin"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == DASHBOARD
    assert int(read_view()) == 0, "the switch back did not store admin view"
    page = _dashboard(client)
    assert ADMIN_BAR in page and others_session in page, "admin view did not come back"
