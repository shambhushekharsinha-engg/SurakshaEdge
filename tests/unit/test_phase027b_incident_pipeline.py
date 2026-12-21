"""Offline reliability tests for Phase 2.7B live incident pipeline."""

from __future__ import annotations

import math

from fastapi.testclient import TestClient

from api.main import app


def test_webcam_status_reports_video_only(monkeypatch):
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    client = TestClient(app)
    resp = client.get("/api/webcam/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["stats"]["audio_available"] is False
    assert data["raw_footage_persisted"] is False
    assert data["privacy_mode"] == "VOLATILE_RAM_ONLY"


def test_health_endpoint_reports_live_structure():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert "ws_clients" in data
    assert "cameras" in data


def test_invalid_nan_score_rejected_helper():
    def is_qualifying_score(score: float | None, threshold: float = 0.62) -> bool:
        if score is None or not isinstance(score, (int, float)):
            return False
        if math.isnan(score) or math.isinf(score):
            return False
        return score >= threshold

    assert is_qualifying_score(None) is False
    assert is_qualifying_score(float("nan")) is False
    assert is_qualifying_score(float("inf")) is False
    assert is_qualifying_score(0.45) is False
    assert is_qualifying_score(0.62) is True
