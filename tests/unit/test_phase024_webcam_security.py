"""Phase 0.24 unit tests for webcam latency metrics and deployment auth."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from api.auth_guard import verify_deployment_token
from api.webcam import webcam_status


def test_webcam_status_exposes_latency_percentiles():
    st = webcam_status()
    assert "avg_latency_ms" in st
    assert "p50_latency_ms" in st
    assert "p95_latency_ms" in st
    assert "active" in st


def test_deployment_auth_rejects_unauthorized(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "phase024-token")
    with pytest.raises(HTTPException) as exc:
        verify_deployment_token(None)
    assert exc.value.status_code == 401
    assert verify_deployment_token("Bearer phase024-token") == "authenticated"
