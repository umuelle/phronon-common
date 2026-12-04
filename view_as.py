"""An administrator's educator view (owner, 4 December 2026).

An administrator can switch a tool to "educator view": the navigation bar
turns the educators' colour, the administrator's pages and powers go, and the
dashboard lists only the account's own sessions, exactly as an educator sees
the tool. "Switch to admin view" turns it back; the view chosen stays across
signing out and in. The choice is a column of the account row in each tool
(`admins.educator_view`), so it needs no cookie of its own.

A tool applies `apply` to the row its sign-in lookup returns, after the
session checks that depend on the role, and everything downstream (routes,
templates, the account kit's Users pages) then sees an educator. The real
role stays on the row as `real_role`; `real_role()` reads it, and the kit
uses it wherever the role decides a security rule (two-factor is required of
an administrator in either view).
"""
from __future__ import annotations

from typing import Optional

#: The account table's column holding the choice: 1 is educator view.
COLUMN = "educator_view"
#: The address the navigation bar's switch posts to (`view` = educator | admin).
SWITCH_URL = "/backoffice/view"
VIEWS = ("educator", "admin")


def is_admin(role: object) -> bool:
    """Whether a role value names an administrator ('admin' or 'ADMIN')."""
    return str(role or "").lower() == "admin"


def _educator_role(role: str) -> str:
    """The educator value in the spelling the tool uses for its roles."""
    return "EDUCATOR" if role.isupper() else "educator"


def apply(row: Optional[dict]) -> Optional[dict]:
    """The signed-in account as the tool should treat it: an administrator in
    educator view becomes an educator, with `real_role` and `educator_view`
    set; every other row comes back unchanged."""
    if not row or not is_admin(row.get("role")) or not row.get(COLUMN):
        return row
    role = str(row["role"])
    return {**row, "role": _educator_role(role), "real_role": role, "educator_view": True}


def real_role(row: Optional[dict]) -> Optional[str]:
    """The account's own role, whichever view it is in."""
    if not row:
        return None
    role = row.get("real_role") or row.get("role")
    return None if role is None else str(role)
