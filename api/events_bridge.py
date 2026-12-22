"""Unified alert/advisory persistence & WebSocket broadcast bridge.

Ensures real events from Webcam, Video URL streams, and Upload inspections:
1. Persist to Mission Control SQLite (`api.mission_control._default_store`).
2. Persist to the main dashboard EventStore (`api.main.store`).
3. Broadcast in real time over `/ws/alerts` using the captured FastAPI loop.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_main_loop: Optional[asyncio.AbstractEventLoop] = None


def register_event_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Capture FastAPI's running asyncio event loop for thread-safe WS broadcasts."""
    global _main_loop
    _main_loop = loop


def _category_for_source(source_type: str) -> str:
    if source_type == "video_url":
        return "video_url_detection"
    if source_type == "upload":
        return "video_upload_detection"
    return "live_webcam_detection"


def dispatch_detection_event(
    *,
    camera_id: str,
    tier: str,
    source_type: str = "webcam",
    severity: str = "MEDIUM",
    k_score: float = 0.0,
    s_score: float = 0.0,
    motion_score: float = 0.0,
    persons_detected: int = 0,
    bboxes: Optional[list] = None,
    latency_ms: float = 0.0,
    reason: str = "",
    detection_mode: str = "yolov8_pose",
    audio_mode: str = "none",
    fallback_active: bool = False,
) -> Dict[str, Any]:
    """Persist and broadcast an ALERT or ADVISORY event. Returns IDs & payload."""
    if tier not in ("ALERT", "ADVISORY"):
        return {"incident_id": None, "event_id": None, "event": None}

    event_id = f"live-{uuid.uuid4().hex[:12]}"
    ts_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    incident_id: Optional[str] = None
    category = _category_for_source(source_type)

    # 1. Mission Control SQLite store
    try:
        from api.mission_control import IncidentCreateRequest, _default_store

        vision_label = (
            f"motion_heuristic={motion_score:.4f} (fallback)"
            if fallback_active
            else f"persons={persons_detected}, K_t={k_score:.4f}"
        )
        req = IncidentCreateRequest(
            alert_tier=tier,
            category=category,
            vision_result=vision_label,
            audio_result=f"S_t={s_score:.4f}" if s_score > 0.0 else "UNAVAILABLE",
            audio_model_type=audio_mode if s_score > 0.0 else "none",
            fusion_decision=tier,
            reason=reason
            or f"{source_type} {tier}: camera={camera_id}, K_t={k_score:.4f}, S_t={s_score:.4f}",
            missing_modalities=[] if s_score > 0.0 else ["audio"],
            latency_ms=latency_ms,
            is_simulated=False,
        )
        inc = _default_store.create_incident(req)
        incident_id = str(inc["incident_id"])
    except Exception as exc:
        logger.error("Failed to persist Mission Control incident: %s", exc)

    # 2. Main dashboard EventStore & WebSocket payload
    event_payload: Dict[str, Any] = {
        "type": "event",
        "event_id": event_id,
        "incident_id": incident_id,
        "camera_id": camera_id,
        "ts_utc": ts_utc,
        "tier": tier,
        "severity": severity,
        "source": source_type,
        "detection_mode": detection_mode,
        "fallback_active": fallback_active,
        "reason": reason,
        "gps": {"lat": 28.4600, "lon": 77.4952},
        "scores": {
            "K_t": round(float(k_score), 4),
            "S_t": round(float(s_score), 4),
            "motion": round(float(motion_score), 4),
            "dt_s": 0.0,
        },
        "bboxes": bboxes or [],
        "latency_ms": {"pipeline": round(float(latency_ms), 2), "dispatch": 1.0},
        "_simulated": False,
    }

    try:
        import api.main as main_mod

        main_mod.store.save_event(event_payload)
        broadcast_coro = main_mod._broadcast(
            {k: v for k, v in event_payload.items() if not k.startswith("_")}
        )
        loop = _main_loop
        if loop is not None and loop.is_running():
            asyncio.run_coroutine_threadsafe(broadcast_coro, loop)
        else:
            # Running inside an active async context (e.g. direct call) or sync TestClient
            try:
                running = asyncio.get_running_loop()
                running.create_task(broadcast_coro)
            except RuntimeError:
                broadcast_coro.close()
    except Exception as exc:
        logger.error("Failed to save/broadcast live dashboard event: %s", exc)

    return {"incident_id": incident_id, "event_id": event_id, "event": event_payload}
