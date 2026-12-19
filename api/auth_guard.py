"""Phase 0.23: Explicit deployment-mode authentication guard."""

from __future__ import annotations

import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException


def verify_deployment_token(
    authorization: Optional[str] = Header(default=None),
) -> str:
    """Enforce Bearer token when SURAKSHA_API_TOKEN is set (deployment mode).

    When SURAKSHA_API_TOKEN is unset, returns 'local_demo'.
    """
    expected = os.environ.get("SURAKSHA_API_TOKEN", "").strip()
    if not expected:
        return "local_demo"
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    provided = authorization[len("Bearer ") :].strip()
    if not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid Bearer token")
    return "authenticated"
