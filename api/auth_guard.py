"""Phase 0.23: Explicit deployment-mode authentication guard."""

from __future__ import annotations

import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException, WebSocket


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


async def verify_websocket_token(websocket: WebSocket) -> Optional[str]:
    """Authenticate a WebSocket connection before sending protected data.

    Returns 'local_demo' when SURAKSHA_API_TOKEN is unset, 'authenticated' when
    a valid Bearer header or ?token= query param is provided, or None after closing
    with WS 1008 (Policy Violation). Never logs or echoes token values.
    """
    expected = os.environ.get("SURAKSHA_API_TOKEN", "").strip()
    if not expected:
        return "local_demo"
    auth_header = websocket.headers.get("authorization", "")
    provided = ""
    if auth_header.startswith("Bearer "):
        provided = auth_header[len("Bearer ") :].strip()
    if not provided:
        provided = websocket.query_params.get("token", "").strip()
    if not provided or not hmac.compare_digest(provided, expected):
        await websocket.close(code=1008, reason="Unauthorized")
        return None
    return "authenticated"
