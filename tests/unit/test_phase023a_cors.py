"""Unit tests for Phase 2.3A CORS_ALLOWED_ORIGINS configuration."""

from __future__ import annotations

import pytest

from api.cors_config import DEFAULT_LOCAL_ORIGINS, parse_cors_allowed_origins


def test_default_local_origins_when_unset():
    assert parse_cors_allowed_origins("") == DEFAULT_LOCAL_ORIGINS
    assert parse_cors_allowed_origins("   ") == DEFAULT_LOCAL_ORIGINS


def test_explicit_vercel_and_local_origins():
    raw = "https://surakshaedge.vercel.app/, http://localhost:8000"
    assert parse_cors_allowed_origins(raw) == [
        "https://surakshaedge.vercel.app",
        "http://localhost:8000",
    ]


def test_wildcard_rejected_with_credentials():
    with pytest.raises(ValueError, match="Wildcard"):
        parse_cors_allowed_origins("*", allow_credentials=True)


def test_wildcard_allowed_only_without_credentials():
    assert parse_cors_allowed_origins("*", allow_credentials=False) == ["*"]
