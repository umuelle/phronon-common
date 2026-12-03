"""The guard on the hub's addresses in every tool (`/api/internal/`).

The hub reads and changes a tool's accounts over localhost, at addresses that
answer only a caller holding THAT tool's own provisioning secret in the
`X-Provision-Secret` header (`require_internal_secret`). The addresses
themselves are phronon_common.users_kit's (`build_hub_accounts_router`: the
list, a new educator account, switching one off or on; TO DO FL-157) and each
tool's `/api/internal/schedule`.

Until 3 December 2026 this module also described a `provision-account` contract
(name, sector, external id, an invite flag) of which only Drawbridge carried an
adapter, and nothing called it. The users kit's addresses replaced it, using
the same code as each tool's own Users page.

Security: the secret is the in-app guard (constant-time compare below). nginx
also keeps /api/internal/ off the internet, since hub-to-tool calls stay on the
host, and the shared CSRF check leaves the prefix alone (csrf.INTERNAL_PREFIX):
a browser's cookies open nothing there.
"""
from __future__ import annotations

import hmac
import os
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from fastapi.responses import JSONResponse
    from starlette.requests import Request

    from .registry import ToolIdentity

PROVISION_HEADER = "X-Provision-Secret"


def verify_secret(provided: str | None, expected: str | None) -> bool:
    """Constant-time comparison of the shared provisioning secret."""
    if not provided or not expected:
        return False
    return hmac.compare_digest(str(provided), str(expected))


def secret_env_var(tool: ToolIdentity) -> str:
    """The environment variable holding THIS tool's provisioning secret.

    Derived from the registry's entitlement key, which is what the hub already
    uses to look the secret up (`Phronon/fleet_client.py`). Seven tools spelled
    the name out by hand — `PROVISION_SECRET_DRAWBRIDGE_DRAMA` and so on — and a
    name typed twice is a name that can be typed differently once.
    """
    return f"PROVISION_SECRET_{tool.entitlement_key.upper()}"


def require_internal_secret(request: Request, tool: ToolIdentity) -> Optional[JSONResponse]:
    """`None` if the caller presented this tool's secret; a 401 response if not.

        denied = require_internal_secret(request, TOOL)
        if denied:
            return denied

    THIS tool's own secret, and only its own (G4 / FL-028, completed 20 August
    2026). The shared PROVISION_SECRET fallback is gone: while it existed, one
    credential opened all nine over the server's internal network, and a
    fallback that works is a fallback nobody removes. An empty value fails
    closed — every request 401s until the .env has it.

    The response import is lazy so this module keeps working without the `web`
    extra; the seven copies of this guard imported it inside the route for the
    same reason.
    """
    from fastapi.responses import JSONResponse

    expected = os.getenv(secret_env_var(tool), "")
    provided = request.headers.get(PROVISION_HEADER, "")
    if expected and verify_secret(provided, expected):
        return None
    return JSONResponse({"status": "error", "detail": "unauthorized"}, status_code=401)
