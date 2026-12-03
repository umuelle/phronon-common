"""The account list a tool gives the hub, and the hub's changes to it
(users_kit.build_hub_accounts_router, TO DO FL-157).

The route is the shared kit's, and the kit's own suite drives it
(tests/test_users_kit.py). What only a tool's own suite can show is that the
route is mounted there, answers to THAT tool's secret and no other, and reads
that tool's account table and session counts. Each tool calls
`assert_the_hub_reads_accounts` from its own tests with accounts it just made,
and `assert_the_hub_manages_accounts` with an address no account has yet.

Nothing here imports pytest: the caller hands in `monkeypatch.setenv`.
"""
from __future__ import annotations

from typing import Any, Callable

from phronon_common import provisioning, users_kit
from phronon_common.registry import ToolIdentity

SECRET = "hub-accounts-test-secret-000000000000"  # pragma: allowlist secret (test value)
#: The hub account the changes are made in the name of; the tool's audit rows carry it.
HUB_BY = "hub-owner@example.invalid"
#: How the tools name the owner column of their reset links.
_TOKEN_OWNERS = ("admin_id", "user_id", "educator_id", "facilitator_id")


def assert_the_hub_reads_accounts(client: Any, tool: ToolIdentity,
                                  setenv: Callable[[str, str], Any],
                                  expected: dict[str, dict]) -> dict[str, dict]:
    """Ask `client` (a browser signed in to nothing) for the account list.

    `expected` maps an address to the fields that account must show, for
    example `{"a@example.invalid": {"role": "admin", "sessions": 2}}`.
    Returns every listed account by address.
    """
    url, header = users_kit.HUB_ACCOUNTS_URL, provisioning.PROVISION_HEADER
    name = provisioning.secret_env_var(tool)

    # No secret on the server: nobody gets in, an empty header included.
    setenv(name, "")
    for sent in ({}, {header: ""}, {header: SECRET}):
        r = client.get(url, headers=sent)
        assert r.status_code == 401, f"{url} answered {r.status_code} with no secret configured"

    setenv(name, SECRET)
    for sent in ({}, {header: "wrong"}, {header: SECRET + "x"}):
        r = client.get(url, headers=sent)
        assert r.status_code == 401, f"{url} answered {r.status_code} to {sent!r}"
        assert "accounts" not in r.text, "a refused caller was shown the list"

    r = client.get(url, headers={header: SECRET})
    assert r.status_code == 200, f"{url} answered {r.status_code}: {r.text[:200]}"
    assert "$2" not in r.text, "the answer carries something that looks like a password hash"
    answer = r.json()
    assert answer.get("tool") == tool.entitlement_key, answer.get("tool")
    assert isinstance(answer.get("generated_at"), str)
    accounts = answer.get("accounts")
    assert isinstance(accounts, list) and accounts, "no accounts listed"

    listed: dict[str, dict] = {}
    for account in accounts:
        assert set(account) == set(users_kit.HUB_ACCOUNT_FIELDS), sorted(account)
        assert isinstance(account["email"], str) and account["email"] == account["email"].lower()
        assert isinstance(account["name"], str)
        assert account["role"] in ("admin", "educator"), account["role"]
        assert isinstance(account["active"], bool) and isinstance(account["two_factor"], bool)
        assert account["last_sign_in"] is None or isinstance(account["last_sign_in"], str)
        assert isinstance(account["sessions"], int) and account["sessions"] >= 0
        assert account["email"] not in listed, f"{account['email']} is listed twice"
        listed[account["email"]] = account

    for email, fields in expected.items():
        assert email.lower() in listed, f"{email} is not in the list"
        for field, value in fields.items():
            assert listed[email.lower()][field] == value, (
                f"{email}: {field} is {listed[email.lower()][field]!r}, expected {value!r}")

    assert client.head(url, headers={header: SECRET}).status_code == 200
    return listed


def assert_the_hub_manages_accounts(client: Any, tool: ToolIdentity,
                                    setenv: Callable[[str, str], Any], *,
                                    new_email: str, existing: dict[str, str]) -> None:
    """Make, switch off and switch on an account through the hub's addresses.

    `new_email` must have no account yet; the caller deletes the one this makes.
    `existing` maps addresses of accounts the caller made to their role
    ("admin" or "educator"); each must be active, and stays as it is.
    No mail leaves: the shared mail functions send nothing without SMTP_PASSWORD.
    """
    url, header = users_kit.HUB_ACCOUNTS_URL, provisioning.PROVISION_HEADER
    off, on = users_kit.HUB_DEACTIVATE_URL, users_kit.HUB_ACTIVATE_URL
    name = provisioning.secret_env_var(tool)
    setenv("SMTP_PASSWORD", "")
    new_email = new_email.lower()
    body = {"email": new_email, "name": "Hub Made", "by": HUB_BY}

    def listed() -> dict[str, dict]:
        r = client.get(url, headers={header: SECRET})
        assert r.status_code == 200, r.text[:200]
        return {a["email"]: a for a in r.json()["accounts"]}

    # No secret on the server, or the wrong one: nothing changes.
    for configured, sent in (("", {}), ("", {header: SECRET}),
                             (SECRET, {}), (SECRET, {header: "wrong"})):
        setenv(name, configured)
        for path in (url, off, on):
            r = client.post(path, json=body, headers=sent)
            assert r.status_code == 401, f"POST {path} answered {r.status_code} to {sent!r}"
    setenv(name, SECRET)
    assert new_email not in listed(), "a refused caller made an account"

    def post(path: str, payload: Any) -> tuple[int, dict]:
        r = client.post(path, json=payload, headers={header: SECRET})
        data = r.json()
        assert data.get("tool") == tool.entitlement_key, data
        return r.status_code, data

    # A request it cannot act on is refused and changes nothing.
    for path in (url, off, on):
        for payload in (["not", "an", "object"], {"email": "not an address"}, {}):
            status, data = post(path, payload)
            assert status == 400 and data.get("error"), (path, payload, status, data)
    status, data = post(url, {"email": new_email, "name": "   "})
    assert status == 400 and data.get("error"), "an account without a name was accepted"
    assert new_email not in listed()

    # A new address: an educator account, active, never signed in.
    status, data = post(url, body)
    assert (status, data.get("result")) == (200, "created"), data
    assert isinstance(data.get("invitation_sent"), bool)
    made = listed()[new_email]
    assert (made["role"], made["active"], made["last_sign_in"], made["name"]) == (
        "educator", True, None, "Hub Made"), made
    # Asked again: nothing new, and the state is reported.
    status, data = post(url, {**body, "name": "Another Name"})
    assert (status, data.get("result"), data.get("active"), data.get("role")) == (
        200, "exists", True, "educator"), data
    assert listed()[new_email]["name"] == "Hub Made"

    # Off and on, each told apart from "already so".
    for path, result, active in ((off, "deactivated", False), (off, "already_inactive", False),
                                 (on, "activated", True), (on, "already_active", True)):
        status, data = post(path, {"email": new_email, "by": HUB_BY})
        assert (status, data.get("result")) == (200, result), (path, data)
        assert listed()[new_email]["active"] is active, (path, result)
    status, data = post(off, {"email": new_email, "by": HUB_BY})
    assert data.get("result") == "deactivated"
    status, data = post(url, body)
    assert (data.get("result"), data.get("active")) == ("exists", False), data
    post(on, {"email": new_email, "by": HUB_BY})

    # Somebody else's account is never made again, renamed or given a new role.
    before = listed()
    for email, role in existing.items():
        status, data = post(url, {"email": email, "name": "Hub Made"})
        assert (status, data.get("result"), data.get("role"), data.get("active")) == (
            200, "exists", role, True), (email, data)
    after = listed()
    for email in existing:
        assert after[email.lower()] == before[email.lower()], f"{email} was changed"

    for path in (off, on):
        status, data = post(path, {"email": "nobody-here@example.invalid"})
        assert (status, data.get("result")) == (200, "missing"), data


def forget_made_account(execute: Callable[[str, Any], Any], email: str,
                        reset_token_owner: str) -> None:
    """Remove the account `assert_the_hub_manages_accounts` made, its links and
    the audit rows made in the hub's name. `execute(sql, params)` is the tool's
    own; `reset_token_owner` the owner column of its password_reset_tokens."""
    if reset_token_owner not in _TOKEN_OWNERS:
        raise ValueError(f"unknown owner column {reset_token_owner!r}")
    email = email.lower()
    execute("DELETE FROM audit_log WHERE admin_email = %s", (HUB_BY,))
    execute(f"DELETE FROM password_reset_tokens WHERE {reset_token_owner} IN "
            f"(SELECT id FROM admins WHERE email = %s)", (email,))
    execute("DELETE FROM admins WHERE email = %s", (email,))
