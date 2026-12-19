"""Phase 0.25: Webcam-to-inference, model-unavailable, error, incident, cleanup & auth tests."""

from __future__ import annotations

import base64
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import cv2
import numpy as np
from fastapi.testclient import TestClient

from api import mission_control as mc_mod
from api import webcam as webcam_mod
from api.auth_guard import verify_deployment_token
from api.main import app


def _make_jpeg_b64(width: int = 64, height: int = 64) -> str:
    img = np.zeros((height, width, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _reset_webcam_state() -> None:
    with webcam_mod._stream_lock:
        webcam_mod._active_stream_camera = None
        webcam_mod._latencies_ms.clear()
        webcam_mod._input_ts.clear()
        webcam_mod._processed_ts.clear()
        webcam_mod._last_frame_stats.update(
            {
                "frames_received": 0,
                "frames_processed": 0,
                "frames_dropped": 0,
                "inference_errors": 0,
                "last_tier": "NONE",
                "last_status": "IDLE",
                "last_k_score": 0.0,
                "last_s_score": 0.0,
                "last_latency_ms": 0.0,
                "p50_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
                "input_fps": 0.0,
                "processed_fps": 0.0,
                "last_timestamp_utc": None,
                "audio_available": False,
                "model_available": False,
                "last_incident_id": None,
            }
        )
    with webcam_mod._pipeline_lock:
        webcam_mod._cached_pose = None
        webcam_mod._camera_pipelines.clear()


def test_webcam_frame_to_inference_reads_Kt_capital(monkeypatch, tmp_path: Path) -> None:
    _reset_webcam_state()
    temp_store = mc_mod.IncidentStore(db_path=tmp_path / "incidents.db")
    monkeypatch.setattr(mc_mod, "_default_store", temp_store)

    fake_pose = SimpleNamespace(
        is_available=True,
        predict=lambda frame, ts_ns: [SimpleNamespace(track_id=1)],
    )
    fake_kin = SimpleNamespace(
        flag=True,
        update=lambda poses, ts_ns: SimpleNamespace(K_t=0.82),
    )
    fake_fusion = SimpleNamespace(
        update=lambda **kw: SimpleNamespace(
            tier="ALERT",
            reason=f"Vision+Audio gate: K={kw['K_t']:.2f} S={kw['S_t']:.2f}",
        )
    )
    monkeypatch.setattr(
        webcam_mod, "_get_or_create_pipeline", lambda cid: (fake_pose, fake_kin, fake_fusion)
    )

    client = TestClient(app)
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    resp = client.post(
        "/api/webcam/analyze-frame",
        json={"frame_b64": _make_jpeg_b64(), "audio_score": 0.85, "camera_id": "cam-test"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "OK"
    assert body["tier"] == "ALERT"
    assert body["k_score"] == 0.82
    assert body["s_score"] == 0.85
    assert body["persons_detected"] == 1
    assert body["model_available"] is True
    assert body["incident_id"] is not None

    saved = temp_store.get_incident(body["incident_id"])
    assert saved is not None
    assert saved["alert_tier"] == "ALERT"
    assert saved["category"] == "live_webcam_detection"
    assert saved["status"] == "NEW"
    assert saved["is_simulated"] is False
    assert "K_t=0.8200" in saved["timeline"]["vision_result"]
    assert "S_t=0.8500" in saved["timeline"]["audio_result"]


def test_webcam_model_unavailable_not_safe_none(monkeypatch) -> None:
    _reset_webcam_state()
    unavailable_pose = SimpleNamespace(is_available=False, predict=lambda *a, **k: [])
    monkeypatch.setattr(
        webcam_mod,
        "_get_or_create_pipeline",
        lambda cid: (unavailable_pose, MagicMock(), MagicMock()),
    )
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    client = TestClient(app)
    resp = client.post(
        "/api/webcam/analyze-frame",
        json={"frame_b64": _make_jpeg_b64(), "camera_id": "cam-nomodel"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "MODEL_UNAVAILABLE"
    assert body["tier"] == "MODEL_UNAVAILABLE"
    assert body["model_available"] is False
    assert body["k_score"] is None
    assert body["incident_id"] is None


def test_webcam_inference_exception_returns_500(monkeypatch) -> None:
    _reset_webcam_state()
    broken_pose = SimpleNamespace(
        is_available=True,
        predict=MagicMock(side_effect=RuntimeError("boom-inference")),
    )
    monkeypatch.setattr(
        webcam_mod,
        "_get_or_create_pipeline",
        lambda cid: (broken_pose, MagicMock(), MagicMock()),
    )
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    client = TestClient(app)
    resp = client.post(
        "/api/webcam/analyze-frame",
        json={"frame_b64": _make_jpeg_b64(), "camera_id": "cam-err"},
    )
    assert resp.status_code == 500
    assert "boom-inference" in resp.json()["detail"]
    status = client.get("/api/webcam/status").json()["stats"]
    assert status["inference_errors"] == 1
    assert status["frames_dropped"] == 1
    assert status["last_status"] == "INFERENCE_ERROR"


def test_webcam_camera_unavailable_and_cleanup(monkeypatch) -> None:
    _reset_webcam_state()

    class _ClosedCap:
        def __init__(self, idx):
            self.released = False

        def isOpened(self):
            return False

        def release(self):
            self.released = True

    monkeypatch.setattr(cv2, "VideoCapture", _ClosedCap)
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    client = TestClient(app)
    resp = client.get("/api/webcam/stream?camera=0")
    assert resp.status_code == 503
    assert webcam_mod._active_stream_camera is None


def test_deployment_auth_all_three_routers(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "phase025-secret-token")

    endpoints = [
        ("GET", "/api/webcam/status", None),
        ("GET", "/api/mission-control/incidents", None),
        ("POST", "/api/video/validate-url", {"url": "https://example.com/v.mp4"}),
    ]
    for method, path, payload in endpoints:
        # No token -> 401
        r_none = client.request(method, path, json=payload)
        assert r_none.status_code == 401, f"{method} {path} expected 401 without token"

        # Invalid token -> 401
        r_bad = client.request(
            method, path, json=payload, headers={"Authorization": "Bearer wrong-token"}
        )
        assert r_bad.status_code == 401, f"{method} {path} expected 401 with bad token"

        # Valid token -> permitted (not 401)
        r_ok = client.request(
            method,
            path,
            json=payload,
            headers={"Authorization": "Bearer phase025-secret-token"},
        )
        assert r_ok.status_code != 401, f"{method} {path} unexpectedly rejected valid token"

    # Local demo mode when unset
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    assert verify_deployment_token(None) == "local_demo"
