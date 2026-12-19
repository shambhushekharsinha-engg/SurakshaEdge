"""CORS origin parsing and validation for SurakshaEdge (Phase 2.3A)."""

from __future__ import annotations

import os

DEFAULT_LOCAL_ORIGINS: list[str] = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]


def parse_cors_allowed_origins(
    raw: str | None = None,
    *,
    allow_credentials: bool = True,
) -> list[str]:
    """Parse comma-separated CORS_ALLOWED_ORIGINS safely.

    - Falls back to localhost development origins when unset/blank.
    - Rejects wildcard ``*`` when ``allow_credentials`` is True.
    """
    value = os.getenv("CORS_ALLOWED_ORIGINS", "") if raw is None else raw
    origins = [item.strip().rstrip("/") for item in value.split(",") if item.strip()]
    if not origins:
        return list(DEFAULT_LOCAL_ORIGINS)

    if allow_credentials and "*" in origins:
        raise ValueError(
            "Wildcard '*' origin is forbidden in CORS_ALLOWED_ORIGINS when credentials are enabled."
        )

    return origins
