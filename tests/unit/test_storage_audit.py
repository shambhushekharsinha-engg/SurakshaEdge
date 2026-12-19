"""Unit tests for the Data & Storage Transparency Center and webcam status."""

from __future__ import annotations

from api.mission_control import api_storage_audit_export, build_storage_audit
from api.webcam import webcam_status


def test_storage_audit_returns_verifiable_structure():
    audit = build_storage_audit()
    assert audit["dpdp_2023_data_minimization"] is True
    assert "incident_metadata_db" in audit
    assert "disk" in audit and audit["disk"]["total_bytes"] > 0
    assert isinstance(audit["categories"], list)
    assert len(audit["categories"]) >= 5
    cat_names = {c["category"] for c in audit["categories"]}
    assert "model_weights" in cat_names
    assert "reports_and_logs" in cat_names
    assert "retention_rules" in audit
    assert audit["retention_rules"]["live_webcam_frames"].startswith("Not persisted")


def test_storage_audit_export_is_sanitized():
    export = api_storage_audit_export()
    assert export["export_format"] == "sanitized_json_v1"
    assert export["contains_raw_footage"] is False
    assert export["contains_credentials"] is False


def test_webcam_status_initial_state():
    status = webcam_status()
    assert "active" in status
    assert status["privacy_mode"] == "VOLATILE_RAM_ONLY"
    assert status["raw_footage_persisted"] is False
    assert "stats" in status
