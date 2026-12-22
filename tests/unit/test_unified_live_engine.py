"""Tests for the unified LiveDetectionEngine, webcam alert/advisory pipeline,
and Video URL / stream ingestion (backward-compatible offline checks).
"""

from __future__ import annotations

import base64
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from fastapi.testclient import TestClient

from api import main as main_mod
from api import mission_control as mc_mod
from api import url_safety
from api import video_upload as vu_mod
from api import webcam as webcam_mod
from edge.fusion import FusionGate
from edge.live_engine import LiveDetectionEngine, resolve_sensitivity

ROOT = Path(__file__).resolve().parents[2]


def _make_frame(val: int = 0, box: tuple[int, int, int, int] | None = None) -> np.ndarray:
    img = np.full((240, 320, 3), val, dtype=np.uint8)
    if box is not None:
        x1, y1, x2, y2 = box
        img[y1:y2, x1:x2] = 255 - val
    return img


def _b64(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def test_motion_fallback_streak_cooldown_and_telemetry() -> None:
    eng = LiveDetectionEngine()
    cam = "test-cam-motion"
    eng.reset_source(cam)

    # Frame 0: baseline dark frame
    r0 = eng.process_frame(_make_frame(0), camera_id=cam, use_motion_fallback=True, sensitivity="high", cooldown_s=5.0)
    assert r0["status"] == "OK"
    assert r0["detection_mode"] == "motion_heuristic_fallback"
    assert r0["model_available"] is False
    assert r0["fallback_active"] is True
    assert r0["tier"] == "NONE"

    # Frame 1: big motion flash -> streak=1 (< required 2) -> still NONE (debounce works)
    r1 = eng.process_frame(_make_frame(240), camera_id=cam, use_motion_fallback=True, sensitivity="high", cooldown_s=5.0)
    assert r1["telemetry"]["streak"]["motion"] == 1
    assert r1["tier"] == "NONE"

    # Frame 2: second big motion flash -> streak=2 -> triggers ALERT immediately
    r2 = eng.process_frame(_make_frame(0), camera_id=cam, use_motion_fallback=True, sensitivity="high", cooldown_s=5.0)
    assert r2["tier"] in ("ALERT", "ADVISORY")
    assert r2["severity"] in ("HIGH", "CRITICAL", "MEDIUM")
    assert r2["telemetry"]["top_detections"]
    assert r2["telemetry"]["active_thresholds"]["sensitivity"] == "high"
    assert r2["telemetry"]["last_inference_utc"] is not None

    # Frame 3: suppressed by cooldown (no DB/feed spam)
    r3 = eng.process_frame(_make_frame(240), camera_id=cam, use_motion_fallback=True, sensitivity="high", cooldown_s=5.0)
    assert r3["suppressed_by_cooldown"] is True
    assert r3["tier"] == "NONE"
    assert r3["cooldown_remaining_s"] > 0.0


def test_alert_escalates_during_advisory_cooldown() -> None:
    eng = LiveDetectionEngine()
    cam = "test-escalate"
    eng.reset_source(cam)

    # Trigger audio-only ADVISORY (streak=2)
    eng.process_frame(_make_frame(0), camera_id=cam, use_motion_fallback=True, sensitivity="high", audio_score=0.60, audio_mode="client_rms")
    r_adv = eng.process_frame(_make_frame(0), camera_id=cam, use_motion_fallback=True, sensitivity="high", audio_score=0.60, audio_mode="client_rms")
    assert r_adv["tier"] == "ADVISORY"

    # Escalate immediately to ALERT via motion + audio
    r_alert = eng.process_frame(_make_frame(240), camera_id=cam, use_motion_fallback=True, sensitivity="high", audio_score=0.75, audio_mode="client_rms")
    assert r_alert["tier"] == "ALERT"
    assert r_alert["escalated"] is True


def test_model_unavailable_preserved_when_fallback_disabled() -> None:
    eng = LiveDetectionEngine()
    res = eng.process_frame(_make_frame(0), camera_id="nomodel", use_motion_fallback=False, model_available=False)
    assert res["status"] == "MODEL_UNAVAILABLE"
    assert res["tier"] == "MODEL_UNAVAILABLE"
    assert res["model_available"] is False
    assert res["k_score"] is None


def test_single_person_advisory_threshold_configurable() -> None:
    # Default preserves Case E (>=0.75); configured advisory_k allows single-person K_t=0.65
    cfg = resolve_sensitivity("medium")
    assert cfg.advisory_k_threshold < 0.70  # solves single-person Q_p=0 cap

    g = FusionGate(
        advisory_k_threshold=cfg.advisory_k_threshold,
        advisory_k_sustain_s=cfg.advisory_k_sustain_s,
    )
    tiers = [g.update(False, False, 0.65, 0.0, int((10.0 + i * 0.2) * 1e9)).tier for i in range(6)]
    assert "ADVISORY" in tiers


def test_url_safety_streams_and_ssrf() -> None:
    assert url_safety.validate_and_classify_url("https://example.com/clip.mp4").classification == "supported_direct_media"
    assert url_safety.validate_and_classify_url("https://example.com/live.m3u8").classification == "supported_direct_media"
    assert url_safety.validate_and_classify_url("rtsp://cam.example.com:554/stream1").classification == "supported_rtsp_stream"
    assert url_safety.validate_and_classify_url("https://www.youtube.com/watch?v=9sgeDnRWkqA").classification == "supported_platform_integration"
    assert url_safety.validate_and_classify_url("http://localhost:8000/secret").classification == "blocked_ssrf"
    assert url_safety.validate_and_classify_url("http://127.0.0.1/admin").classification == "blocked_ssrf"
    assert url_safety.validate_and_classify_url("http://169.254.169.254/latest/meta-data/").classification == "blocked_ssrf"
    assert url_safety.validate_and_classify_url("http://10.0.0.1/internal.mp4").classification == "blocked_ssrf"
    assert url_safety.validate_and_classify_url("file:///etc/passwd").classification == "invalid_url"
    assert url_safety.validate_and_classify_url("https://example.com/about").classification == "unsupported_page_url"


def test_webcam_analyze_frame_unified_and_config_api(monkeypatch, tmp_path: Path) -> None:
    temp_store = mc_mod.IncidentStore(db_path=tmp_path / "inc.db")
    monkeypatch.setattr(mc_mod, "_default_store", temp_store)
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    monkeypatch.setattr(
        webcam_mod,
        "_get_or_create_pipeline",
        lambda cid: (SimpleNamespace(is_available=False, predict=lambda *a, **k: []), None, None),
    )
    webcam_mod.reset_webcam_session()

    client = TestClient(main_mod.app)
    r_cfg = client.post("/api/webcam/config", json={"sensitivity": "high", "cooldown_s": 5.0})
    assert r_cfg.status_code == 200
    assert r_cfg.json()["config"]["sensitivity"] == "high"

    # Send 3 alternating frames with motion fallback enabled
    client.post("/api/webcam/analyze-frame", json={"frame_b64": _b64(_make_frame(0)), "camera_id": "wb-1", "use_motion_fallback": True})
    client.post("/api/webcam/analyze-frame", json={"frame_b64": _b64(_make_frame(250)), "camera_id": "wb-1", "use_motion_fallback": True})
    r3 = client.post("/api/webcam/analyze-frame", json={"frame_b64": _b64(_make_frame(0)), "camera_id": "wb-1", "use_motion_fallback": True})
    assert r3.status_code == 200
    body = r3.json()
    assert body["tier"] in ("ALERT", "ADVISORY")
    assert body["fallback_active"] is True
    assert body["incident_id"] is not None
    assert body["event_id"] is not None
    assert "telemetry" in body

    r_tel = client.get("/api/webcam/telemetry?camera_id=wb-1")
    assert r_tel.status_code == 200
    assert "wb-1" in r_tel.json()["sources"]


def test_video_url_endpoint_rejection_and_synthetic_clip(monkeypatch, tmp_path: Path) -> None:
    temp_store = mc_mod.IncidentStore(db_path=tmp_path / "inc2.db")
    monkeypatch.setattr(mc_mod, "_default_store", temp_store)
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)

    client = TestClient(main_mod.app)
    # SSRF rejected with structured hint
    r_ssrf = client.post("/api/video/analyze-url", json={"url": "http://127.0.0.1/secret.mp4"})
    assert r_ssrf.status_code == 200
    assert r_ssrf.json()["status"] == "URL_REJECTED"
    assert r_ssrf.json()["classification"] == "blocked_ssrf"

    # Synthetic local clip through unified run_video_frame_inspection
    clip = ROOT / "data" / "clips" / "synthetic_short.mp4"
    if clip.exists():
        report = vu_mod.run_video_frame_inspection(clip, sample_every=5, max_frames=10, use_motion_fallback=True)
        assert report["inspection_status"] == "INSPECTION_COMPLETED"
        assert report["sampled_frames"] > 0
        assert report["detection_mode"] in ("yolov8_pose", "motion_heuristic_fallback")
        assert "telemetry" in report


def test_dashboard_html_contracts_preserved() -> None:
    html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
    # Existing Phase 2.4B / 2.8 contracts
    for token in (
        '<script src="/config.js"></script>',
        'id="p28-truth-strip"',
        "API: NOT VERIFIED",
        "MODEL: NOT VERIFIED",
        "WEBCAM AUDIO: VIDEO-ONLY (audio_available: false)",
        "INCIDENT STORE: SQLite local architecture",
        "MODEL: MODEL READY",
        "MODEL: MODEL UNAVAILABLE",
        "data.stats.model_available",
        "data.stats.audio_available",
        "apiFetch('/health')",
        "apiFetch('/api/webcam/status')",
        # New Live Sentinel features
        'id="ls-advisory-banner"',
        'id="ls-debug-panel"',
        'id="ls-event-log"',
        'id="ls-tab-url"',
        'id="ls-tab-upload"',
        "/api/video/analyze-url",
        "/api/video/stream-url",
    ):
        assert token in html, f"Missing expected token in dashboard/index.html: {token}"
