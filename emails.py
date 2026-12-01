"""Shared transactional-email building — canonical Phronon design.

This is the source of truth for the password-reset email look/feel. Tools that
can import phronon_common should call `build_password_reset_message()` /
`send_password_reset()` here; tools that vendor their own services/email.py keep
the same markup (copy it from this module). Only the tool name / sender differ.

Harmonization O1 — branded HTML + plain-text multipart, June 14, 2026.
"""
import html as _html
import logging
import os
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Mapping, Optional

# How long a confirm-your-new-address link lives, in hours. The policy is
# account.py's; the mail states it, so it reads the same number.
from .account import EMAIL_CHANGE_HOURS  # noqa: F401 (re-exported)

logger = logging.getLogger(__name__)

_HEX_COLOUR = re.compile(r"#[0-9A-Fa-f]{6}")


def recipient_domain(address: object) -> str:
    """A log-safe stand-in for a recipient address: `"@domain"`, or a placeholder.

    ONE implementation, fleet-wide, since 16 August 2026. There were four —
    Controversy Generator, Polarity Profiler, Whiteout and Moral Mirror each grew their own,
    the last of them written the same week with a comment saying "there is no
    shared helper for it, so it lives here". They had already diverged, and not
    harmlessly: three of the four returned `"@not-an-address"` for a string
    with no `@` in it, which logs the WHOLE thing — so a participant who
    mistyped their address had their raw input written to the journal in full,
    by the very helper that exists to stop exactly that. Three also left
    surrounding whitespace in. CG's was the strict one, and this is CG's, which
    is the rule when consolidating: promote the strictest copy, never the most
    convenient (harmonization wave 2, 29 July).

    WHY REDACT AT ALL. Participant addresses are personal data and journald
    retention on this host is open-ended relative to the tools' own rules, so
    an address logged here outlives the response it belongs to and the deletion
    promised for it — a log line quietly undoing a retention rule.

    WHY KEEP THE DOMAIN. It is what makes a mail log useful: it separates "the
    whole university's mail server is refusing us" from "one person mistyped
    their address", and it identifies nobody.
    """
    # str() before strip(): this is called from exception handlers and
    # background workers, where whatever went wrong may hand us something that
    # is not a string at all — and a raise HERE would replace the error being
    # reported with its own, losing the incident. The loose per-tool copies
    # coerced; the strict one did not, so consolidating on the strict one meant
    # taking its robustness gap with it.
    if not address:
        return "(no address)"
    address = str(address).strip()
    if "@" not in address:
        return "(no address)"
    domain = address.rsplit("@", 1)[-1]
    return "@" + domain if domain else "(no address)"


#: The header band's colour in the fleet's mails.
HEADER_BACKGROUND = "#0F1B2D"


def branded_html(tool_name: str, inner_html: str, card_width: int = 520,
                 subtitle: str = "", footer_note: str = "", *,
                 suite_line: bool = True,
                 header_background: str = HEADER_BACKGROUND) -> str:
    """Wrap `inner_html` in the fleet's e-mail shell: navy header carrying the
    tool's name, white card, Phronon footer.

    `tool_name` IS the header title — there is deliberately no separate `title`
    argument. The header is branding, and a per-mail heading there ("Your
    results are ready") is how nine tools drift into nine headers again; every
    template already puts its heading in the body, which is where it belongs.
    `subtitle` is the optional second line under it — a standing tagline, not a
    per-mail line: Polarity Profiler's mails carry "Leadership Style Repertoire" (12 August
    2026, added so Polarity Profiler could adopt this shell without losing its header).

    `footer_note` sits above the Phronon line and is for a tool's standing
    disclaimer. It exists because Polarity Profiler's mails carry one that matters: "not a
    psychometric diagnosis or a basis for selection decisions." A shell without
    a slot for it would have quietly dropped that sentence during the
    conversion, which is the sort of thing a cosmetic change is not allowed to
    do. Pass it already localised — this module does no translation.

    ONE copy of this markup, for the reason the fleet keeps one of anything: a
    student in two courses gets mail from the same operator and it should look
    like it. The design started life inside password_reset_bodies() below and
    was hand-copied into Controversy Generator as a Jinja template on 12 August
    2026; that copy is gone and both now render from here (FL/CG-001).

    `tool_name` is the whole of the per-tool branding — the header text — which
    is why "shared shell" and "each project's own look" are not in tension.
    `card_width` widens the card for mails that carry a table; 520 suits prose.

    `suite_line=False` leaves out the closing "Part of Phronon" line, for a
    site whose readers are not told of the suite (the registry's "content"
    kind; owner, 1 December 2026); its `footer_note` then closes the mail.
    `header_background` is the band behind the name, a `#rrggbb` colour: such
    a site's mails carry its own.

    Inline styles and tables, not CSS: mail clients strip <style> blocks, and
    Outlook needs the table scaffolding.
    """
    if not _HEX_COLOUR.fullmatch(header_background):
        raise ValueError(f"header_background must be a #rrggbb colour, not {header_background!r}")
    closing = ('Part of <a href="https://phronon.org" style="color:#888888;">Phronon</a>'
               ' — online tools for practical judgment') if suite_line else ''
    if not (closing or footer_note):
        footer_row = ''
    else:
        footer_row = (
            '<tr><td style="padding:18px 28px;border-top:1px solid #e3e6ea;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;font-size:12px;color:#888888;text-align:center;">'
            + (f'<div style="margin:0{" 0 10px" if closing else ""};line-height:1.5;">{footer_note}</div>'
               if footer_note else '')
            + closing + '</td></tr>')
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"></head>'
        '<body style="margin:0;padding:0;background:#f4f5f7;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        'style="background:#f4f5f7;padding:24px 0;"><tr><td align="center">'
        '<table role="presentation" cellpadding="0" cellspacing="0" '
        f'style="width:100%;max-width:{card_width}px;background:#ffffff;border:1px solid #e3e6ea;border-radius:8px;overflow:hidden;">'
        f'<tr><td style="background:{header_background};padding:20px 28px;">'
        f'<span style="font-family:Georgia,\'Times New Roman\',serif;font-size:18px;font-weight:600;color:#ffffff;">{tool_name}</span>'
        + (f'<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;'
           f'font-size:13px;color:#b4cde1;margin-top:6px;">{subtitle}</div>' if subtitle else '')
        + '</td></tr>'
        '<tr><td style="padding:28px;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.55;color:#222222;">'
        f'{inner_html}'
        '</td></tr>'
        + footer_row
        + '</table></td></tr></table></body></html>'
    )


#: The plain-text closing line of the fleet's mails, under the tool's name.
SUITE_TEXT = "Part of Phronon · https://phronon.org"


def _suite_text(suite_line: bool) -> str:
    """The closing line, or nothing for a site whose readers are not told of
    the suite (`suite_line=False`, as in `branded_html`). Every account mail
    below takes the same switch, for the plain text and the HTML together."""
    return SUITE_TEXT if suite_line else ""


def password_reset_bodies(tool_name: str, reset_url: str, hours: str = "2", *,
        suite_line: bool = True) -> tuple[str, str]:
    """Return (plain_text, html) for a branded password-reset email."""
    text = (
        "Hello,\n\n"
        f"Someone requested a password reset for your {tool_name} account.\n\n"
        f"Open the link below to choose a new password (valid for {hours} hours):\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email — "
        "your password will not change.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">Someone requested a password reset for your <strong>{tool_name}</strong> account. '
        'Click the button below to choose a new password.</p>'
        '<p style="margin:0 0 24px;text-align:center;">'
        f'<a href="{reset_url}" style="display:inline-block;background:#0F1B2D;color:#ffffff;text-decoration:none;font-weight:600;padding:12px 28px;border-radius:6px;">Reset your password</a></p>'
        f'<p style="margin:0 0 16px;color:#555555;font-size:13px;">This link is valid for {hours} hours. '
        'If the button does not work, paste this URL into your browser:<br>'
        f'<a href="{reset_url}" style="color:#0F1B2D;word-break:break-all;">{reset_url}</a></p>'
        '<p style="margin:0;color:#555555;font-size:13px;">If you did not request this, you can safely ignore this email — your password will not change.</p>'
    ), suite_line=suite_line)
    return text, html


def build_password_reset_message(tool_name: str, sender: str, to_email: str,
                                 reset_url: str, hours: str = "2",
                                 subject_prefix: str = "", *,
        suite_line: bool = True) -> MIMEMultipart:
    # subject_prefix exists for the test samples ("[TEST] "), so a sample in
    # the inbox can never be mistaken for a real reset. Production callers
    # leave it empty.
    text, html = password_reset_bodies(tool_name, reset_url, hours, suite_line=suite_line)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{subject_prefix}{tool_name} — password reset"
    msg["From"] = sender
    msg["To"] = to_email
    msg.attach(MIMEText(text, "plain"))
    msg.attach(MIMEText(html, "html"))
    return msg


def send_password_reset(tool_name: str, default_from: str, to_email: str,
                        reset_url: str, subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Send the branded reset email. True when it went to the mail server.

    False when SMTP is not configured: nothing is sent and the link is logged
    or withheld as below. Until 12 October 2026 this returned None either way,
    so an admin's "send reset link" button said "Reset link sent." on a box
    with no SMTP_PASSWORD (TO DO FL-096 (d)). A refused or failed send still
    raises, as before. Callers that must not reveal whether an account exists
    (the self-service request) ignore the value.
    """
    hours = os.getenv("RESET_TOKEN_HOURS", "2")
    if not os.getenv("SMTP_PASSWORD"):
        # A reset URL is a live credential and an address is personal data, so
        # neither is logged by default ANYWHERE (external review, 16 August
        # 2026). This used to withhold the link in production but still log the
        # full address in both branches, and log the live link outright off
        # production — and "off production" is any box where PRODUCTION is
        # unset, which is a weaker guarantee than it looks.
        #
        # LOG_RESET_LINKS=1 is the deliberate, explicit way to get the link
        # while developing without SMTP. It is opt-in and named for what it
        # does, so switching it on is a decision someone made rather than a
        # default they inherited.
        where = recipient_domain(to_email)
        if os.getenv("LOG_RESET_LINKS", "").strip() in ("1", "true", "yes"):
            logger.warning(
                "SMTP not configured — reset link for %s: %s "
                "(LOG_RESET_LINKS is on; never set it in production)",
                where, reset_url,
            )
        elif os.getenv("PRODUCTION", "").strip().lower() in ("1", "true", "yes"):
            logger.error(
                "SMTP not configured (SMTP_PASSWORD unset) — password reset for "
                "%s could not be sent; reset link withheld from logs.", where,
            )
        else:
            logger.warning(
                "SMTP not configured — password reset for %s was not sent. Set "
                "LOG_RESET_LINKS=1 to log the link while developing.", where,
            )
        return False
    sender = _sender_address(default_from)
    msg = build_password_reset_message(tool_name, sender, to_email, reset_url,
                                       hours, subject_prefix, suite_line=suite_line)
    _smtp_send(sender, to_email, msg)
    return True


# ── transport, shared by every sender below ─────────────────────────────────

def _sender_address(default_from: str) -> str:
    return os.getenv("EMAIL_FROM") or os.getenv("SMTP_FROM") or default_from


SMTP_TIMEOUT_SECONDS = 30


def _smtp_send(sender: str, to_email: str, msg: MIMEMultipart) -> None:
    """The one SMTP conversation in the fleet.

    Extracted from `send_password_reset` unchanged (17 August 2026) so the mails
    added since do not each grow their own copy of the host/port/STARTTLS
    handling — the drift that `recipient_domain` above is a monument to.
    """
    # A timeout, so a mail server that stops answering fails the send after
    # 30 s instead of holding the request (or the worker) forever. Since
    # 8 October 2026 some tools send the reset mail before answering the admin.
    with smtplib.SMTP(
        os.getenv("SMTP_HOST", "smtp.ionos.de"),
        int(os.getenv("SMTP_PORT", "587")),
        timeout=SMTP_TIMEOUT_SECONDS,
    ) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(os.getenv("SMTP_USER", sender), os.getenv("SMTP_PASSWORD", ""))
        smtp.sendmail(sender, [to_email], msg.as_string())


def _unsendable(what: str, to_email: str, link: str = "") -> None:
    """Log an unsent mail the way `send_password_reset` does, and for its reasons.

    `link`, when given, is a live credential: it is withheld from the journal
    unless LOG_RESET_LINKS is explicitly on, and the address is never written in
    full. The variable keeps its name deliberately — one switch for "log the
    links while developing", not one per mail type.
    """
    where = recipient_domain(to_email)
    if link and os.getenv("LOG_RESET_LINKS", "").strip() in ("1", "true", "yes"):
        logger.warning("SMTP not configured — %s link for %s: %s "
                       "(LOG_RESET_LINKS is on; never set it in production)",
                       what, where, link)
    elif os.getenv("PRODUCTION", "").strip().lower() in ("1", "true", "yes"):
        logger.error("SMTP not configured (SMTP_PASSWORD unset) — %s for %s could "
                     "not be sent%s.", what, where,
                     "; link withheld from logs" if link else "")
    else:
        logger.warning("SMTP not configured — %s for %s was not sent.%s", what, where,
                       " Set LOG_RESET_LINKS=1 to log the link while developing."
                       if link else "")


def list_unsubscribe_headers(unsubscribe_url: str) -> dict:
    """The two headers that give a mailing-list mail its one-click unsubscribe
    (RFC 8058): the mail program shows its own Unsubscribe control and, when
    the reader uses it, POSTs `List-Unsubscribe=One-Click` to the address,
    without opening a page. Hand the result to `_multipart(headers=...)`.

    The address must be https and must end the subscription on that POST
    alone: no sign-in, no second step, no CSRF token (the mail program has
    none). A localhost address is accepted for a run on the Mac."""
    if not unsubscribe_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise ValueError("a one-click unsubscribe address must be https")
    if any(c in unsubscribe_url for c in "<>\r\n \t"):
        raise ValueError("a one-click unsubscribe address has no spaces, line breaks or angle brackets")
    return {"List-Unsubscribe": f"<{unsubscribe_url}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def _multipart(subject: str, sender: str, to_email: str, text: str, html: str,
               headers: Optional[Mapping[str, str]] = None) -> MIMEMultipart:
    """`headers`: further header lines, as `list_unsubscribe_headers` gives
    them. The four the message always carries cannot be replaced this way."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    for name, value in (headers or {}).items():
        if name.lower() in ("subject", "from", "to", "content-type", "mime-version"):
            raise ValueError(f"the header {name} is set by the message itself")
        if "\r" in value or "\n" in value:
            raise ValueError(f"the header {name} holds a line break")
        msg[name] = value
    msg.attach(MIMEText(text, "plain"))
    msg.attach(MIMEText(html, "html"))
    return msg


# ── account self-service mails (Manage account, 17 August 2026) ─────────────
# Three mails, and each one exists because the change it reports can otherwise
# be made silently by whoever is holding the session:
#
#   confirm  → to the NEW address. The change does not happen until this comes
#              back, which is what stops a typo becoming a permanent lockout and
#              a borrowed session becoming a takeover.
#   notice   → to the OLD address, at the moment the change is REQUESTED rather
#              than applied. The real owner hears about it while the link is
#              still unused and there is still something they can do.
#   2fa reset→ to the account whose second factor an administrator cleared. An
#              admin resetting somebody's 2FA is legitimate and routine; it is
#              also exactly what taking over an account looks like, so it is
#              never something the account holder learns only by noticing.

def email_change_confirm_bodies(tool_name: str, confirm_url: str, hours: str = "2", *,
        suite_line: bool = True) -> tuple[str, str]:
    text = (
        "Hello,\n\n"
        f"This address was given as the new sign-in address for a {tool_name} account.\n\n"
        f"Open the link below to confirm it (valid for {hours} hours):\n\n"
        f"{confirm_url}\n\n"
        "Until you do, the account keeps its current address and nothing changes.\n\n"
        "If you were not expecting this, you can ignore this mail — without this "
        "link the address cannot be changed.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">This address was given as the new sign-in address '
        f'for a <strong>{tool_name}</strong> account. Confirm it below.</p>'
        '<p style="margin:0 0 24px;text-align:center;">'
        f'<a href="{confirm_url}" style="display:inline-block;background:#0F1B2D;color:#ffffff;'
        'text-decoration:none;font-weight:600;padding:12px 28px;border-radius:6px;">'
        'Confirm this address</a></p>'
        f'<p style="margin:0 0 16px;color:#555555;font-size:13px;">This link is valid for {hours} hours. '
        'If the button does not work, paste this URL into your browser:<br>'
        f'<a href="{confirm_url}" style="color:#0F1B2D;word-break:break-all;">{confirm_url}</a></p>'
        '<p style="margin:0;color:#555555;font-size:13px;">Until then the account keeps its '
        'current address. If you were not expecting this, ignore this mail — without this link '
        'the address cannot be changed.</p>'
    ), suite_line=suite_line)
    return text, html


def send_email_change_confirm(tool_name: str, default_from: str, to_email: str,
                              confirm_url: str, subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Send the confirm-your-new-address link. True once the mail server took
    it; False without SMTP (logged), as `send_password_reset` answers (TO DO
    FL-104, 26 October 2026; None before)."""
    hours = str(EMAIL_CHANGE_HOURS)
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("e-mail address confirmation", to_email, confirm_url)
        return False
    sender = _sender_address(default_from)
    text, html = email_change_confirm_bodies(tool_name, confirm_url, hours, suite_line=suite_line)
    _smtp_send(sender, to_email, _multipart(
        f"{subject_prefix}{tool_name} — confirm your new e-mail address",
        sender, to_email, text, html))
    return True


def email_change_notice_bodies(tool_name: str, new_email: str, *,
        suite_line: bool = True) -> tuple[str, str]:
    text = (
        "Hello,\n\n"
        f"Somebody asked to change the sign-in address of your {tool_name} account "
        f"to:\n\n    {new_email}\n\n"
        "Nothing has changed yet. The new address has to be confirmed from a link "
        "sent to it before it replaces this one.\n\n"
        "If that was you, there is nothing to do here.\n\n"
        "If it was NOT you, somebody is signed in to your account: change your "
        "password now, and switch on two-factor login while you are there.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">Somebody asked to change the sign-in address of your '
        f'<strong>{tool_name}</strong> account to:</p>'
        f'<p style="margin:0 0 16px;padding:12px 16px;background:#f4f5f7;border-radius:6px;'
        f'word-break:break-all;"><strong>{new_email}</strong></p>'
        '<p style="margin:0 0 16px;">Nothing has changed yet — the new address has to be '
        'confirmed from a link sent to it before it replaces this one.</p>'
        '<p style="margin:0 0 16px;color:#555555;font-size:13px;">If that was you, there is '
        'nothing to do here.</p>'
        '<p style="margin:0;color:#555555;font-size:13px;"><strong>If it was not you</strong>, '
        'somebody is signed in to your account: change your password now, and switch on '
        'two-factor login while you are there.</p>'
    ), suite_line=suite_line)
    return text, html


def send_email_change_notice(tool_name: str, default_from: str, to_email: str,
                             new_email: str, subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Tell the CURRENT address that a change was requested. No link inside.
    True once sent; False without SMTP."""
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("e-mail address change notice", to_email)
        return False
    sender = _sender_address(default_from)
    text, html = email_change_notice_bodies(tool_name, new_email, suite_line=suite_line)
    _smtp_send(sender, to_email, _multipart(
        f"{subject_prefix}{tool_name} — a change of e-mail address was requested",
        sender, to_email, text, html))
    return True


# ── an administrator's mails about somebody else's account (users kit) ──────
# Two mails (FL-133, 12 November 2026):
#
#   invitation → to a NEW account. The administrator types no password; the
#                person sets their own from this link, which is the only way
#                in until they have.
#   change     → to the address an account HAD when an administrator changed
#                its address or its role. Legitimate and routine, and also
#                what moving an account away from its holder looks like, so
#                the holder never learns of it only by being signed out.

def account_invitation_bodies(tool_name: str, set_url: str, hours: int = 72, *,
        suite_line: bool = True) -> tuple[str, str]:
    text = (
        "Hello,\n\n"
        f"An administrator created a {tool_name} account for this address.\n\n"
        f"Open the link below to set your password (valid for {hours} hours):\n\n"
        f"{set_url}\n\n"
        "After that you sign in with this address and your password. If the link "
        "has expired, ask the administrator to send a new one.\n\n"
        "If you did not expect this, you can ignore this e-mail: without the link "
        "nobody can use the account.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">An administrator created a <strong>{tool_name}</strong> '
        'account for this address. Click the button below to set your password.</p>'
        '<p style="margin:0 0 24px;text-align:center;">'
        f'<a href="{set_url}" style="display:inline-block;background:#0F1B2D;color:#ffffff;text-decoration:none;font-weight:600;padding:12px 28px;border-radius:6px;">Set your password</a></p>'
        f'<p style="margin:0 0 16px;color:#555555;font-size:13px;">This link is valid for {hours} hours. '
        'If it has expired, ask the administrator to send a new one. If the button does not work, '
        'paste this URL into your browser:<br>'
        f'<a href="{set_url}" style="color:#0F1B2D;word-break:break-all;">{set_url}</a></p>'
        '<p style="margin:0;color:#555555;font-size:13px;">If you did not expect this, you can ignore '
        'this e-mail: without the link nobody can use the account.</p>'
    ), suite_line=suite_line)
    return text, html


def send_account_invitation(tool_name: str, default_from: str, to_email: str,
                            set_url: str, hours: int = 72, subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """The link on which the holder of a new account sets a password. True once
    the mail server took it; False without SMTP (the link is a live credential
    and is logged only under LOG_RESET_LINKS, like a reset link)."""
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("account invitation", to_email, set_url)
        return False
    sender = _sender_address(default_from)
    text, html = account_invitation_bodies(tool_name, set_url, hours, suite_line=suite_line)
    _smtp_send(sender, to_email, _multipart(
        f"{subject_prefix}{tool_name} — set the password for your new account",
        sender, to_email, text, html))
    return True


def account_change_notice_bodies(tool_name: str, new_email: str = "", new_role: str = "", *,
        suite_line: bool = True) -> tuple[str, str]:
    """`new_email` and `new_role` ("admin" or "educator") name what changed;
    an empty one did not change."""
    changes = []
    if new_email:
        changes.append(f"The sign-in address is now: {new_email}")
    if new_role:
        changes.append("The role is now: "
                       + ("administrator" if new_role == "admin" else "educator"))
    lines = "\n".join(f"    {c}" for c in changes)
    text = (
        "Hello,\n\n"
        f"An administrator of {tool_name} changed the account that signs in with "
        "this address.\n\n"
        f"{lines}\n\n"
        "The account was signed out everywhere"
        + (", and links mailed to this address no longer work. Sign in with the "
           "new address and the same password." if new_email else
           ". Sign in again with the same password.")
        + "\n\n"
        "If you did not expect this, contact the administrator of your "
        f"{tool_name} installation.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    items = "".join(
        f'<p style="margin:0 0 8px;padding:12px 16px;background:#f4f5f7;border-radius:6px;'
        f'word-break:break-all;">{c}</p>' for c in changes)
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">An administrator of <strong>{tool_name}</strong> changed '
        'the account that signs in with this address.</p>'
        f'{items}'
        '<p style="margin:16px 0 16px;">The account was signed out everywhere'
        + (', and links mailed to this address no longer work. Sign in with the new address '
           'and the same password.' if new_email else '. Sign in again with the same password.')
        + '</p>'
        '<p style="margin:0;color:#555555;font-size:13px;">If you did not expect this, contact '
        f'the administrator of your {tool_name} installation.</p>'
    ), suite_line=suite_line)
    return text, html


def send_account_change_notice(tool_name: str, default_from: str, to_email: str,
                               new_email: str = "", new_role: str = "",
                               subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Tell the address an account HAD that an administrator changed its
    address or role. No link inside. True once sent; False without SMTP."""
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("account change notice", to_email)
        return False
    sender = _sender_address(default_from)
    text, html = account_change_notice_bodies(tool_name, new_email, new_role, suite_line=suite_line)
    _smtp_send(sender, to_email, _multipart(
        f"{subject_prefix}{tool_name} — an administrator changed your account",
        sender, to_email, text, html))
    return True


def two_factor_reset_bodies(tool_name: str, account_url: str, *,
        suite_line: bool = True) -> tuple[str, str]:
    text = (
        "Hello,\n\n"
        f"An administrator has reset two-factor login on your {tool_name} account.\n\n"
        "Your next sign-in will ask for your password only. Your old authenticator "
        "entry and your old recovery codes no longer work — delete them.\n\n"
        "You can set two-factor login up again here:\n\n"
        f"{account_url}\n\n"
        "If you did not ask for this, tell your administrator: it means somebody "
        "else can now sign in with your password alone.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">An administrator has reset two-factor login on your '
        f'<strong>{tool_name}</strong> account.</p>'
        '<p style="margin:0 0 16px;">Your next sign-in will ask for your password only. Your '
        'old authenticator entry and your old recovery codes no longer work — delete them.</p>'
        '<p style="margin:0 0 24px;text-align:center;">'
        f'<a href="{account_url}" style="display:inline-block;background:#0F1B2D;color:#ffffff;'
        'text-decoration:none;font-weight:600;padding:12px 28px;border-radius:6px;">'
        'Set it up again</a></p>'
        '<p style="margin:0;color:#555555;font-size:13px;">If you did not ask for this, tell your '
        'administrator: it means somebody else can now sign in with your password alone.</p>'
    ), suite_line=suite_line)
    return text, html


def send_two_factor_reset_notice(tool_name: str, default_from: str, to_email: str,
                                 account_url: str, subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Tell an account that an administrator cleared its second factor.
    True once sent; False without SMTP.

    `account_url` is a plain page address behind the login, not a credential —
    it is logged with the rest of the line when SMTP is missing.
    """
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("two-factor reset notice", to_email)
        return False
    sender = _sender_address(default_from)
    text, html = two_factor_reset_bodies(tool_name, account_url, suite_line=suite_line)
    _smtp_send(sender, to_email, _multipart(
        f"{subject_prefix}{tool_name} — two-factor login was reset",
        sender, to_email, text, html))
    return True


# ── Two-factor confirmation (2 October 2026) ────────────────────────────────
# Sent by the account holder's own action: switching two-factor on, moving it
# to a new authenticator, making a new set of recovery codes, or adding or
# removing a passkey. Modelled on
# the mail GitHub sends after enrolment, with one difference: GitHub can show
# the codes again, the fleet cannot (only hashes are stored), so the mail
# points to making NEW codes instead. It doubles as the alarm for the case the
# audit rows record silently: a second factor appearing on an account its
# owner did not enrol is an intruder locking the owner out.
#
# Never the codes or the secret: a mailbox is not where they belong, and the
# mail goes out at the same moment the codes are on the owner's screen.

#: event -> (subject tail, the sentence saying what happened)
TWO_FACTOR_EVENTS = {
    "enabled": ("two-factor login is on",
                "You have just switched on two-factor login"),
    "replaced": ("two-factor login moved to a new authenticator",
                 "You have just moved two-factor login to a new authenticator app"),
    "codes_regenerated": ("new recovery codes",
                          "You have just made a new set of recovery codes"),
    # Passkeys (FL-065). A passkey signs in on its own, so one appearing on an
    # account its owner did not add is the strongest takeover signal there is.
    "passkey_added": ("a passkey was added",
                      "A passkey was just added"),
    "passkey_removed": ("a passkey was removed",
                        "A passkey was just removed"),
}

#: Events about the recovery codes, which get the "check you saved them" part.
_CODE_EVENTS = {"enabled", "replaced", "codes_regenerated"}


def two_factor_confirmation_bodies(tool_name: str, account_url: str,
                                   event: str = "enabled", *,
        suite_line: bool = True) -> tuple[str, str]:
    _subject, happened = TWO_FACTOR_EVENTS[event]
    old_codes = (" Your previous recovery codes no longer work."
                 if event in ("replaced", "codes_regenerated") else "")
    if event in _CODE_EVENTS:
        middle_text = (
            "Please check that you have saved your recovery codes somewhere safe, "
            "such as your password manager. They are the only way back into your "
            "account if you lose your phone or delete your authenticator app.\n\n"
            "The codes were shown once and cannot be shown again. If you did not save "
            "them, make a new set on your account page:\n\n")
        middle_html = (
            '<p style="margin:0 0 16px;">Please check that you have saved your recovery codes '
            'somewhere safe, such as your password manager. They are the only way back into '
            'your account if you lose your phone or delete your authenticator app.</p>'
            '<p style="margin:0 0 16px;">The codes were shown once and cannot be shown again. '
            'If you did not save them, make a new set on your account page.</p>')
    else:
        middle_text = ("A passkey signs in to your account on its own, without your "
                       "password. You can see and remove your passkeys on your account "
                       "page:\n\n")
        middle_html = ('<p style="margin:0 0 16px;">A passkey signs in to your account on its '
                       'own, without your password. You can see and remove your passkeys on '
                       'your account page.</p>')
    text = (
        "Hello,\n\n"
        f"{happened} on your {tool_name} account.{old_codes}\n\n"
        f"{middle_text}"
        f"{account_url}\n\n"
        "If this was not you, tell your administrator now: somebody else may be "
        "signed in to your account.\n\n"
        f"— {tool_name}\n"
        + _suite_text(suite_line)
    )
    html = branded_html(tool_name, (
        '<p style="margin:0 0 16px;">Hello,</p>'
        f'<p style="margin:0 0 16px;">{happened} on your '
        f'<strong>{tool_name}</strong> account.{old_codes}</p>'
        f'{middle_html}'
        '<p style="margin:0 0 24px;text-align:center;">'
        f'<a href="{account_url}" style="display:inline-block;background:#0F1B2D;color:#ffffff;'
        'text-decoration:none;font-weight:600;padding:12px 28px;border-radius:6px;">'
        'Open my account</a></p>'
        '<p style="margin:0;color:#555555;font-size:13px;">If this was not you, tell your '
        'administrator now: somebody else may be signed in to your account.</p>'
    ), suite_line=suite_line)
    return text, html


def send_two_factor_confirmation(tool_name: str, default_from: str, to_email: str,
                                 account_url: str, event: str = "enabled",
                                 subject_prefix: str = "", *,
        suite_line: bool = True) -> bool:
    """Confirm a two-factor change the account holder just made.

    `event` is a key of TWO_FACTOR_EVENTS. A failed send is logged, never
    raised: the change itself has already been saved, and the user is looking
    at their codes. The answer says what happened instead: True once the mail
    server took the mail, False without SMTP or after a failed send.
    `account_url` is a plain page behind the login, not a credential.
    """
    if event not in TWO_FACTOR_EVENTS:
        raise ValueError(f"unknown two-factor event {event!r}")
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("two-factor confirmation", to_email)
        return False
    sender = _sender_address(default_from)
    text, html = two_factor_confirmation_bodies(tool_name, account_url, event, suite_line=suite_line)
    subject_tail = TWO_FACTOR_EVENTS[event][0]
    try:
        _smtp_send(sender, to_email, _multipart(
            f"{subject_prefix}{tool_name} — {subject_tail}",
            sender, to_email, text, html))
    except Exception:
        logger.exception("two-factor confirmation to %s failed",
                         recipient_domain(to_email))
        return False
    return True


# ── Participant resume and withdrawal links (3 September 2026) ──────────────
# The two participant-facing mails the fleet identity mechanism needs, worded
# once. Tools with their own locales (Polarity Profiler, Whiteout, Layoff)
# may keep bilingual bodies of their own; the English wording below is the
# reference they translate. Both mails are sent in response to a request
# that answers uniformly whether or not the address exists, so a failure
# here is logged and never surfaced to the requester.

def participant_resume_bodies(tool_name: str, resume_url: str, minutes: int = 30) -> tuple[str, str]:
    safe_url = _html.escape(resume_url)
    text = (f"Someone — probably you — asked to continue your {tool_name} session on a "
            f"new device. This link works once and expires in {minutes} minutes:\n\n"
            f"{resume_url}\n\nIf you did not ask for this, ignore this message; "
            f"nothing changes.")
    html = (f"<h2>Continue on this device</h2>"
            f"<p>Someone — probably you — asked to continue your {tool_name} session on a "
            f"new device. This link works <strong>once</strong> and expires in "
            f"<strong>{minutes} minutes</strong>.</p>"
            f"<p><a href=\"{safe_url}\">Continue your session</a></p>"
            f"<p>If you did not ask for this, ignore this message; nothing changes.</p>")
    return text, html


def send_participant_resume(tool_name: str, default_from: str, to_email: str,
                            resume_url: str, minutes: int = 30,
                            subject_prefix: str = "") -> bool:
    """True once the mail server took the mail; False when SMTP is not
    configured and nothing was sent. `participant.send_resume_link` stores the
    link only after a True. A refused SMTP conversation raises."""
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("participant resume link", to_email, resume_url)
        return False
    sender = _sender_address(default_from)
    text, html = participant_resume_bodies(tool_name, resume_url, minutes)
    msg = _multipart(f"{subject_prefix}{tool_name} — continue your session", sender, to_email,
                     text, branded_html(tool_name, html))
    _smtp_send(sender, to_email, msg)
    return True


def withdrawal_link_bodies(tool_name: str, withdraw_url: str, deadline: str = "",
                           research: bool = True) -> tuple[str, str]:
    """The link mail's text and HTML. `research`: whether the tool keeps a
    pseudonymous research record past the deadline, as its notice says. A tool
    that keeps none passes False, and the mail promises nothing about one
    (Layoff and OrgDesignSim, TO DO FL-091, 7 October 2026)."""
    safe_url = _html.escape(withdraw_url)
    if not deadline:
        until = " It keeps working for as long as we hold data that this link can delete."
    elif research:
        until = (f" You can use it until {deadline}, when your identifying data is removed anyway;"
                 f" any pseudonymous research record you agreed to keep stays deletable with the "
                 f"same link for as long as it exists.")
    else:
        until = f" You can use it until {deadline}, when your identifying data is removed anyway."
    text = (f"Here is your personal deletion link for {tool_name}. Opening it lets you delete "
            f"your submission; nothing happens until you confirm on the page.{until}\n\n"
            f"{withdraw_url}\n\nThis link replaces any earlier deletion link we sent you. "
            f"If you did not ask for it, ignore this message.")
    html = (f"<h2>Your deletion link</h2>"
            f"<p>Here is your personal deletion link for {tool_name}. Opening it lets you delete "
            f"your submission; nothing happens until you confirm on the page.{_html.escape(until)}</p>"
            f"<p><a href=\"{safe_url}\">Delete my submission</a></p>"
            f"<p>This link replaces any earlier deletion link we sent you. If you did not ask "
            f"for it, ignore this message.</p>")
    return text, html


def send_withdrawal_link(tool_name: str, default_from: str, to_email: str,
                         withdraw_url: str, deadline: str = "",
                         subject_prefix: str = "", research: bool = True) -> bool:
    """True once the mail was handed to the mail server; False when it could
    not be sent (no SMTP configured). The withdrawal kit stores the link's new
    token only after a True, so a mail that never left keeps the old link
    working (6 October 2026). A refused SMTP conversation raises. `research`:
    see `withdrawal_link_bodies`."""
    if not os.getenv("SMTP_PASSWORD"):
        _unsendable("withdrawal link", to_email, withdraw_url)
        return False
    sender = _sender_address(default_from)
    text, html = withdrawal_link_bodies(tool_name, withdraw_url, deadline, research)
    msg = _multipart(f"{subject_prefix}{tool_name} — your deletion link", sender, to_email,
                     text, branded_html(tool_name, html))
    _smtp_send(sender, to_email, msg)
    return True
