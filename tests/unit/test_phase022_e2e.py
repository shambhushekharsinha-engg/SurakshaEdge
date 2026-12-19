"""Phase 0.22 E2E unit tests for real storage audit metrics and URL validation stage."""

from __future__ import annotations

from api.mission_control import api_storage_audit
from api.video_upload import UrlValidateIn, api_validate_url


def test_storage_audit_returns_real_directory_metrics():
    data = api_storage_audit()
    assert isinstance(data, dict)
    assert "incident_metadata_db" in data or "categories" in data or "storage_categories" in data


def test_url_validation_remains_validation_only_stage():
    res = api_validate_url(UrlValidateIn(url="https://example.com/demo.mp4"))
    assert res["stage"] == "url_validation_only"
    assert res["allowed"] is True
