"""A content site in the fleet (owner, 1 December 2026): a project of pages,
posts and a newsletter, without sessions or participants, whose readers are
not told of the suite. What the shared package offers it: the registry's
`kind`, legal pages that leave out the classroom, a mail shell without the
suite line, and the one-click unsubscribe headers.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from phronon_common import emails, registry  # noqa: E402
from phronon_common.legal import render_legal  # noqa: E402
from phronon_common.legal_content import check_config, finish  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "legal"
DOCS = ("impressum", "legal_notice", "privacy", "cookies", "terms", "index")


# ── the registry ─────────────────────────────────────────────────────────────
def test_every_project_has_one_of_the_three_kinds_and_there_is_one_hub():
    kinds = {key: t.kind for key, t in registry.TOOLS.items()}
    assert set(kinds.values()) <= set(registry.KINDS)
    assert [k for k, kind in kinds.items() if kind == "hub"] == ["phronon"]


def test_the_teaching_tools_are_the_projects_of_kind_teaching():
    assert registry.TEACHING_TOOLS == tuple(
        k for k, t in registry.TOOLS.items() if t.kind == "teaching")
    for key, t in registry.TOOLS.items():
        if t.kind != "teaching":
            assert key not in registry.TEACHING_TOOLS


def test_the_mail_leak_list_names_every_brand_but_the_hubs():
    names = registry.display_names()
    for t in registry.TOOLS.values():
        assert (t.display_name in names) == (t.kind != "hub"), t.key


def test_a_kind_the_fleet_does_not_have_is_refused():
    with pytest.raises(ValueError, match="kind"):
        registry.ToolIdentity(
            key="x", repo_dir="X", github_repo="x", service="x", server_path="/var/www/x",
            port=1, entitlement_key="x", display_name="X", canonical_domain="x.org",
            locales=("en",), kind="shop")


def _identity(**over):
    base = dict(key="x", repo_dir="X", github_repo="x", service="x", server_path="/var/www/x", port=1,
                entitlement_key="x", display_name="X", canonical_domain="x.org", locales=("en",))
    return registry.ToolIdentity(**{**base, **over})


def test_a_staged_project_answers_at_its_staging_name_and_keeps_its_domain_for_mail():
    staged = _identity(staged_at="new.x.org")
    assert staged.live_domain == "new.x.org" and staged.live_url == "https://new.x.org"
    assert staged.public_url == "https://x.org" and staged.default_sender == "info@x.org"
    live = _identity()
    assert live.live_domain == "x.org" and live.live_url == live.public_url


@pytest.mark.parametrize("name", ["new.other.org", "x.org", "www.x.org", "New.x.org", "evilx.org"])
def test_a_staging_name_must_lie_under_the_projects_own_domain(name):
    with pytest.raises(ValueError, match="staged_at"):
        _identity(staged_at=name)


def test_the_trusted_hosts_of_a_staged_project_are_its_staging_name_alone(monkeypatch):
    from phronon_common import hosts
    monkeypatch.setitem(hosts.TOOLS, "x", _identity(staged_at="new.x.org"))
    allowed = hosts.trusted_hosts("x")
    assert "new.x.org" in allowed and "x.org" not in allowed and "www.x.org" not in allowed
    assert {"localhost", "127.0.0.1", "testserver"} <= set(allowed)
    monkeypatch.setitem(hosts.TOOLS, "x", _identity())
    assert hosts.trusted_hosts("x")[:2] == ["x.org", "www.x.org"]


def test_only_a_project_that_is_being_moved_is_staged():
    # Decision Room takes over decision-room.org, where Moral Mirror's door
    # answers until it moves to go.decision-room.org (owner, 17 December 2026).
    assert {k for k, t in registry.TOOLS.items() if t.staged_at} <= {"caseguide", "decision"}


# ── legal pages ──────────────────────────────────────────────────────────────
def _content_site_notice() -> dict:
    raw = json.loads((FIXTURES / "drawbridge.json").read_text(encoding="utf-8"))
    raw.update(name_suite=False, has_participants=False,
               terms_body={"en": "<h2>Using the site</h2><p>READ-AND-QUOTE-WITH-CREDIT.</p>"})
    return raw


def _render_all(raw: dict) -> dict:
    cfg = finish(copy.deepcopy(raw))
    return {doc: render_legal(cfg["key"], doc, "de" if doc == "impressum" else "en", config=cfg)
            for doc in DOCS}


def test_a_content_sites_notice_is_accepted():
    assert check_config(_content_site_notice(), "drawbridge") == []


def test_its_legal_pages_do_not_name_the_suite_or_the_classroom():
    pages = _render_all(_content_site_notice())
    for doc, html in pages.items():
        assert "hronon" not in html, doc
    terms = pages["terms"]
    assert "READ-AND-QUOTE-WITH-CREDIT." in terms
    for classroom in ("Educator responsibilities", "Not an assessment instrument",
                      "participants use the tool", "registered educators"):
        assert classroom not in terms, classroom
    # What every property's terms keep: the shared liability and venue clauses.
    for shared in ("<h2>Liability</h2>", "<h2>Governing law and venue</h2>", "<h2>Scope and parties</h2>"):
        assert shared in terms, shared
    assert "Who is responsible for what" not in pages["privacy"]
    assert "educator account" not in pages["privacy"]
    assert "Administrative audit trail" in pages["privacy"]
    assert "educator" not in pages["index"]


def test_a_teaching_tools_pages_still_carry_the_classroom_sections():
    raw = json.loads((FIXTURES / "drawbridge.json").read_text(encoding="utf-8"))
    pages = _render_all(raw)
    assert "Educator responsibilities" in pages["terms"]
    assert "participants use the tool" in " ".join(pages["terms"].split())
    assert "Who is responsible for what" in pages["privacy"]
    assert "If you use an educator account" in " ".join(pages["privacy"].split())
    assert "educator responsibilities" in " ".join(pages["index"].split())


def test_terms_of_its_own_need_the_no_participants_flag():
    raw = _content_site_notice()
    del raw["has_participants"]
    assert any("has_participants" in p for p in check_config(raw, "drawbridge"))


def test_a_terms_body_without_english_is_refused():
    raw = _content_site_notice()
    raw["terms_body"] = {"de": "<p>x</p>"}
    assert any("terms_body" in p for p in check_config(raw, "drawbridge"))


# ── mail ─────────────────────────────────────────────────────────────────────
def test_the_mail_shell_can_leave_out_the_suite_line_and_carry_the_sites_colour():
    html = emails.branded_html("The Site", "<p>Hello</p>", suite_line=False,
                               header_background="#244426", footer_note="You subscribed on the site.")
    assert "hronon" not in html
    assert "background:#244426" in html and "#0F1B2D" not in html
    assert "You subscribed on the site." in html and "<p>Hello</p>" in html


def test_without_a_note_or_the_suite_line_the_shell_has_no_closing_row():
    html = emails.branded_html("The Site", "<p>Hello</p>", suite_line=False)
    assert "border-top:1px solid #e3e6ea" not in html


def test_the_fleets_mails_keep_their_shell():
    html = emails.branded_html("Whiteout Exercise", "<p>Hello</p>", footer_note="A note.")
    assert 'Part of <a href="https://phronon.org"' in html
    assert "background:#0F1B2D" in html
    assert '<div style="margin:0 0 10px;line-height:1.5;">A note.</div>Part of' in html


ACCOUNT_MAILS = (
    (emails.password_reset_bodies, ("The Site", "https://example.org/r")),
    (emails.email_change_confirm_bodies, ("The Site", "https://example.org/c")),
    (emails.email_change_notice_bodies, ("The Site", "new@example.org")),
    (emails.account_invitation_bodies, ("The Site", "https://example.org/i")),
    (emails.account_change_notice_bodies, ("The Site", "new@example.org", "admin")),
    (emails.two_factor_reset_bodies, ("The Site", "https://example.org/a")),
    (emails.two_factor_confirmation_bodies, ("The Site", "https://example.org/a", "enabled")),
)


@pytest.mark.parametrize("bodies,args", ACCOUNT_MAILS, ids=[b.__name__ for b, _ in ACCOUNT_MAILS])
def test_every_account_mail_can_leave_out_the_suite_line(bodies, args):
    text, html = bodies(*args)
    assert text.rstrip().endswith(emails.SUITE_TEXT) and "phronon.org" in html
    text, html = bodies(*args, suite_line=False)
    assert "hronon" not in text and "hronon" not in html
    assert "The Site" in text and "The Site" in html


def test_a_sender_passes_the_switch_on_to_the_mail(monkeypatch):
    sent = []
    monkeypatch.setenv("SMTP_PASSWORD", "not-a-real-password")
    monkeypatch.setattr(emails, "_smtp_send", lambda sender, to, msg: sent.append(msg.as_string()))
    assert emails.send_password_reset("The Site", "info@example.org", "a@example.org",
                                      "https://example.org/r", suite_line=False) is True
    assert emails.send_account_invitation("The Site", "info@example.org", "a@example.org",
                                          "https://example.org/i", suite_line=False) is True
    assert len(sent) == 2
    import email as email_lib
    for raw in sent:
        for part in email_lib.message_from_string(raw).walk():
            if part.get_content_maintype() == "text":
                assert "hronon" not in part.get_payload(decode=True).decode()


def test_a_header_colour_that_is_not_a_colour_is_refused():
    with pytest.raises(ValueError):
        emails.branded_html("X", "y", header_background='red;" onload="x')


def test_the_one_click_unsubscribe_headers():
    headers = emails.list_unsubscribe_headers("https://example.org/newsletter/unsubscribe/abc")
    assert headers == {"List-Unsubscribe": "<https://example.org/newsletter/unsubscribe/abc>",
                       "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    msg = emails._multipart("Subject", "from@example.org", "to@example.org", "text", "<p>html</p>",
                            headers=headers)
    assert msg["List-Unsubscribe"] == "<https://example.org/newsletter/unsubscribe/abc>"
    assert msg["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert msg["Subject"] == "Subject" and msg["To"] == "to@example.org"


@pytest.mark.parametrize("address", ["http://example.org/u/abc", "https://example.org/u/a b",
                                     "https://example.org/u/abc>\r\nBcc: x@example.org"])
def test_an_unsubscribe_address_that_is_not_plain_https_is_refused(address):
    with pytest.raises(ValueError):
        emails.list_unsubscribe_headers(address)


def test_a_further_header_cannot_replace_the_messages_own_or_carry_a_line_break():
    with pytest.raises(ValueError):
        emails._multipart("s", "a@example.org", "b@example.org", "t", "h", headers={"To": "c@example.org"})
    with pytest.raises(ValueError):
        emails._multipart("s", "a@example.org", "b@example.org", "t", "h",
                          headers={"X-Note": "a\r\nBcc: c@example.org"})


def test_the_account_pages_know_a_content_site_by_its_name():
    """The shared Users and Manage account pages differ for a content site in
    three places (1.125.0): no sessions column, the second role called an
    author, no sentence naming the suite. They read the registry's kind by the
    project's display name; a name the registry does not know is a teaching tool."""
    from phronon_common import account_kit
    assert account_kit.project_kind("The Ultimate Case Guide") == "content"
    assert account_kit.project_kind("Phronon") == "hub"
    assert account_kit.project_kind("Whiteout") == "teaching"
    assert account_kit.project_kind("A tool of a test") == "teaching"
    users = (Path(account_kit.__file__).parent / "account_templates" / "users.html").read_text(encoding="utf-8")
    assert "{% if users_kit.owns_sessions %}<th class=\"col-narrow\">Sessions</th>{% endif %}" in users
    assert "users_kit.second_role" in users
    page = (Path(account_kit.__file__).parent / "account_templates" / "account.html").read_text(encoding="utf-8")
    assert "{% if account_kit.names_suite %} Your other Phronon tools keep their own address.{% endif %}" in page
