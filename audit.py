"""The admin audit trail — one implementation for the whole fleet.

WHY (owner's decision, 12 August 2026 — TO DO FL-002).

Every tool has backoffice accounts that can delete a class, anonymise
responses, create or delete an educator and change a role. The fleet already
answers *who got in* — two-factor, lockout, revocable sessions. Nothing
answered *what they then did*. Two tools had a trail (Orgsim in a table since
1 August, Layoff in a rotating file since 30 July) and seven had none, so after
a compromised account there was nothing to reconstruct.

**A table, not a file.** It is queryable, which is exactly what an educator's
Art. 15 request asks for; it prunes with the retention jobs each tool already
runs; and it is inside the database backup. A file needs its own rotation and
answers none of those.

**Twelve months**, matching what Orgsim and Layoff already used and the ceiling
set for the system log the same day. One number for the fleet is the point: it
is one line in each privacy notice and one period for the legitimate-interest
balance (FL-007) rather than nine.

**This is personal data about educators** — e-mail and IP address — held on
Art. 6(1)(f). That is why it expires, and why every tool's notice says so.

The connection factory is passed in because the tools' db modules do NOT share
an interface: some expose `get_db`, one `get_connection`, another `execute`.
The one thing they all have is a way to hand out a connection.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Mapping, Optional, Sequence

logger = logging.getLogger(__name__)

# Twelve months. Change here, in every tool's privacy notice, and in the
# Art. 30 record together — never one alone.
RETENTION_DAYS = 365

# `admin_email` is stored alongside `admin_id` on purpose: the id is a foreign
# key that goes away when an account is deleted, and "who deleted this account"
# is precisely the question an audit trail exists to answer. The row must still
# make sense after its subject is gone, so no FK constraint either.
SCHEMA = """
CREATE TABLE IF NOT EXISTS `audit_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action` varchar(50) NOT NULL,
  `admin_id` int DEFAULT NULL,
  `admin_email` varchar(255) DEFAULT NULL,
  `subject` varchar(120) DEFAULT NULL,
  `details` json DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_audit_log_admin` (`admin_id`),
  KEY `idx_audit_log_action` (`action`),
  KEY `idx_audit_log_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
"""

# The events worth a row. Keeping the vocabulary in one place is what makes the
# nine trails comparable — "login_failed" must not be "failed_login" elsewhere.
#
# COMPLETE since 6 October 2026 (TO DO FL-089): every name a tool or the account
# kit writes is listed here, and server-ops/audit_wiring_scan.py (deploy step
# 1b) refuses a tool that writes a name this list does not have. Until then the
# list held 18 names while the fleet wrote about 60; nothing compared the two.
# A new event needs its name added here first, in the group it belongs to.
ACTIONS = (
    # Signing in and the account's own security (account kit and the tools'
    # own account pages).
    "login_success", "login_failed", "login_locked", "2fa_failed",
    "password_changed", "password_reset_requested", "password_reset_completed",
    "two_factor_enrolled", "two_factor_enabled", "two_factor_replaced",
    "two_factor_disabled", "two_factor_codes_regenerated", "two_factor_reset_by_admin",
    "passkey_added", "passkey_removed",
    "account_name_changed", "email_change_requested", "email_change_refused",
    "sign_in_change_refused",
    "email_changed",
    # Accounts administered by an admin.
    "admin_created", "admin_deleted", "admin_role_changed",
    "admin_edited", "admin_activated", "admin_deactivated",
    "admin_password_set", "admin_password_reset_sent",
    "educator_created", "bulk_delete_educators",
    # Sessions and their data. Added 16 August 2026, after an external review
    # found each of them already happening in a tool with no row to show for it.
    #
    # The `class_*` action names are IDENTIFIERS and keep their historic prefix:
    # the fleet vocabulary is "session" (README §9, 2 September 2026), but a
    # rename here would rewrite what stored audit rows mean. Nothing visible
    # prints them.
    #
    # `class_edited` covers the CONFIGURATION of a session — its
    # code, date, mode, and the items it asks. Editing those after responses
    # exist changes what the collected answers mean, so "who changed the
    # questions" is exactly the sort of question the trail is for.
    "class_deleted", "class_anonymised", "class_archived", "responses_deleted",
    "class_edited",
    "class_closed", "class_reopened", "class_unarchived",
    # The educator sends results held back for an hour before the hour is up
    # (Peak Season, owner 11 December 2026).
    "results_sent_early",
    "class_gr2_enabled", "class_gr2_disabled",
    "bulk_archive_classes", "bulk_unarchive_classes", "bulk_delete_classes",
    "auto_archive", "auto_anonymize", "retention_postponed",
    "session_code_changed",
    "scenario_create", "scenario_copy",
    # Synonyms one tool wrote before this list was complete (SYNONYMS below).
    "class_anonymized", "session_deleted", "session_edited",
    "scenario_edit", "scenario_close", "scenario_archive", "scenario_unarchive",
    "scenario_delete",
    # One participant's data, changed or entered by the educator.
    #
    # `participant_email_corrected` was already being written verbatim by
    # Layoff; naming it here is what stops the second tool to need it from
    # inventing "participant_email_fixed".
    "participant_email_corrected", "participant_identity_corrected",
    "participant_deleted", "participant_added_by_hand",
    "participant_group_changed", "participant_rejoined_in_class",
    "participant_away", "participant_back", "round2_door_entry",
    "response_added_by_hand", "response_repaired", "response_hidden",
    "ranking_entered_by_hand", "ranking_reset_by_educator",
    "manual_ranking_entered", "manual_ranking_corrected",
    "group_added", "group_renamed", "group_reopened", "groups_reallocated",
    "group_ranking_entered_by_hand", "group_ranking2_entered_by_hand",
    # Messages inside a session (phronon_common.messages, 22 November 2026).
    "message_hidden", "message_shown", "class_messages_off", "class_messages_on",
    # Data leaving the tool.
    "data_exported",
    # A content site's backoffice (the registry's "content" kind, 1 December
    # 2026): its posts, its newsletter subscribers and its readers' questions.
    "post_created", "post_edited", "post_published", "post_unpublished",
    "post_deleted", "post_send_requested",
    "subscriber_edited", "subscriber_deleted",
    "question_handled", "question_deleted",
)

#: A name one tool wrote for an event the vocabulary names otherwise, and the
#: name to use. Both stay in ACTIONS: stored rows keep the name they were
#: written with, and renaming them would rewrite what a trail says happened.
#: server-ops/audit_wiring_scan.py lets only the tools that already write a
#: synonym keep writing it; any other tool must write the name on the right.
SYNONYMS = {
    "class_anonymized": "class_anonymised",       # Layoff
    "session_deleted": "class_deleted",           # Layoff
    "educator_created": "admin_created",          # Layoff
    "session_edited": "class_edited",             # Moral Mirror
    "scenario_edit": "class_edited",              # OrgDesignSim
    "scenario_delete": "class_deleted",           # OrgDesignSim
    "scenario_close": "class_closed",             # OrgDesignSim
    "scenario_archive": "class_archived",         # OrgDesignSim
    "scenario_unarchive": "class_unarchived",     # OrgDesignSim
    # Listed in 2026 and never written: every tool and the account kit write
    # `two_factor_enabled` when an authenticator is first set up.
    "two_factor_enrolled": "two_factor_enabled",
}


# The trail prunes itself: at most once per process per day, a write also
# deletes rows past the retention window. This is what lets four tools that
# have no background retention worker (Whiteout, Moral Mirror, Drawbridge, the
# hub) keep the 12-month promise without growing one — every deploy's live
# login round-trip writes a row, so every tool prunes at least on deploy, and
# any real sign-in does too. Tools that DO have a worker also call prune()
# there, belt and braces.
_PRUNE_EVERY_SECONDS = 24 * 3600
_last_prune_monotonic: Optional[float] = None


def record(get_conn: Callable[[], Any], action: str, *,
           admin_id: Optional[int] = None, admin_email: Optional[str] = None,
           subject: Optional[str] = None, details: Optional[dict] = None,
           ip: Optional[str] = None) -> None:
    """Write one audit row. Never raises.

    An audit write must not be able to break the action it is recording: a
    failed INSERT here would turn "the class was deleted" into a 500 the
    educator sees, which is a worse outcome than a missing row. Failures are
    logged instead.
    """
    global _last_prune_monotonic
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_log (action, admin_id, admin_email, subject, details, ip_address) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (action, admin_id, admin_email, subject,
             json.dumps(details) if details else None, ip),
        )
        now = time.monotonic()
        if _last_prune_monotonic is None or now - _last_prune_monotonic >= _PRUNE_EVERY_SECONDS:
            _last_prune_monotonic = now
            cur.execute(
                "DELETE FROM audit_log WHERE created_at < (NOW() - INTERVAL %s DAY)",
                (RETENTION_DAYS,),
            )
        conn.commit()
        cur.close()
    except Exception as exc:  # noqa: BLE001 — see the docstring
        logger.warning("audit row not written for %s: %s", action, exc)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001, S110 - closing after the work; a failure there is logged above
                pass


def prune(get_conn: Callable[[], Any], days: int = RETENTION_DAYS) -> int:
    """Delete audit rows older than the retention window; return how many.

    Called from each tool's existing retention worker.
    """
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "DELETE FROM audit_log WHERE created_at < (NOW() - INTERVAL %s DAY)",
            (days,),
        )
        deleted = cur.rowcount
        conn.commit()
        cur.close()
        return deleted or 0
    except Exception as exc:  # noqa: BLE001
        logger.error("audit prune failed: %s", exc)
        return 0
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001, S110 - closing after the work; a failure there is logged above
                pass


# There is deliberately NO client_ip() here. phronon_common.request_ip.client_ip
# already answers "whose address is this request really from", including the
# trusted-proxy rule that stops a caller writing its own address into the log.
# A second copy in this module is how the fleet ends up with two answers — the
# same way it ended up with four copies of one e-mail design.
from phronon_common.request_ip import client_ip  # noqa: E402,F401 — re-export


class AuditRecorder:
    """`record()` bound to one project's database — the binding, done once.

    Every tool wrapped record() in a private `_audit(...)` that supplied its own
    connection factory and, in one case, its proxy configuration: nine copies of
    the same four lines, differing only in the name of the callable they closed
    over (`get_db`, `db.get_db`, `database.get_db`, `_audit_conn`). The wrapper
    itself was never the interesting part — but nine of them meant nine places
    to forget `ip=` or to pass `subject` under another name, and Layoff had in
    fact kept the file-era positional signature until FL-021.

    An instance is CALLABLE, so a tool binds it once and every existing call
    site reads the same:

        _audit = AuditRecorder(get_db, TRUSTED_PROXIES)
        _audit("session.delete", request=request, subject=code)

    Keyword-only after the action, deliberately: the per-tool wrappers did not
    agree on what the second positional argument meant — Controversy
    Generator's was `admin`, everyone else's was `request` — so a shared
    positional signature would have rebound arguments silently. No call site in
    the fleet passes one positionally, which is what made this safe to unify.
    """

    __slots__ = ("_get_conn", "_trusted_proxies")

    def __init__(self, get_conn: Callable[[], Any],
                 trusted_proxies: Optional[Sequence[str]] = None) -> None:
        self._get_conn = get_conn
        self._trusted_proxies = trusted_proxies

    def __call__(self, action: str, *, admin: Optional[Mapping[str, Any]] = None,
                 request: Any = None, subject: Optional[str] = None,
                 details: Optional[dict] = None, admin_id: Optional[int] = None,
                 admin_email: Optional[str] = None) -> None:
        """Write one row. Never raises — `record()` guarantees that."""
        if admin is not None:
            # get_current_admin() and friends return a mapping with id/email.
            admin_id = admin_id or admin.get("id")
            admin_email = admin_email or admin.get("email")
        record(self._get_conn, action,
               admin_id=admin_id, admin_email=admin_email,
               subject=subject, details=details,
               ip=client_ip(request, self._trusted_proxies)
               if request is not None else None)
