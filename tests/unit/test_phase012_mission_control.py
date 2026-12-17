"""Phase 0.12 Mission Control, Explainable Incident & Operator Lifecycle tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from api.main import app
from api.mission_control import (
    DEMO_SCENARIOS,
    IncidentCreateRequest,
    IncidentStore,
    IncidentTransitionRequest,
)


def test_readiness_endpoint_separates_statuses():
    client = TestClient(app)
    r = client.get("/api/mission-control/readiness")
    assert r.status_code == 200
    data = r.json()
    assert data["software_health"] == "HEALTHY"
    assert "model_availability" in data
    assert data["dataset_readiness"]["freeze_gate_blocked"] is True
    assert data["real_world_validation"] == "BLOCKED_NO_APPROVED_MEDIA"


def test_incident_lifecycle_persistence_and_invalid_transitions(tmp_path: Path):
    db = tmp_path / "mc.db"
    store1 = IncidentStore(db_path=db)
    inc = store1.create_incident(
        IncidentCreateRequest(
            alert_tier="ALERT",
            category="falls_collapse",
            vision_result="fall_or_collapse_detected",
            audio_result="distress_vocalization_detected",
            audio_model_type="heuristic_energy_fallback",
            fusion_decision="ALERT",
            reason="Test fall+distress",
            latency_ms=40.0,
        )
    )
    assert inc["status"] == "NEW"
    assert inc["timeline"]["audio_model_type"] == "heuristic_energy_fallback"

    # Valid transitions
    inc = store1.transition_incident(
        inc["incident_id"], IncidentTransitionRequest(target_state="ACKNOWLEDGED", operator_id="op1")
    )
    assert inc["status"] == "ACKNOWLEDGED"

    # Duplicate state rejected (409)
    with pytest.raises(HTTPException) as exc_dup:
        store1.transition_incident(
            inc["incident_id"], IncidentTransitionRequest(target_state="ACKNOWLEDGED", operator_id="op1")
        )
    assert exc_dup.value.status_code == 409

    inc = store1.transition_incident(
        inc["incident_id"], IncidentTransitionRequest(target_state="RESOLVED", operator_id="op1")
    )
    assert inc["status"] == "RESOLVED"
    assert len(inc["activity_history"]) == 3

    # Invalid transition from RESOLVED -> ACKNOWLEDGED rejected (400)
    with pytest.raises(HTTPException) as exc_inv:
        store1.transition_incident(
            inc["incident_id"], IncidentTransitionRequest(target_state="ACKNOWLEDGED", operator_id="op1")
        )
    assert exc_inv.value.status_code == 400

    # Persistence across new store instance
    store2 = IncidentStore(db_path=db)
    loaded = store2.get_incident(inc["incident_id"])
    assert loaded is not None
    assert loaded["status"] == "RESOLVED"


def test_controlled_demo_scenarios_via_api():
    client = TestClient(app)
    for sid in DEMO_SCENARIOS:
        r = client.post(f"/api/mission-control/demo/{sid}")
        assert r.status_code == 200
        body = r.json()
        assert body["label"] == "SIMULATED DEMONSTRATION"
        assert body["incident"]["is_simulated"] is True
