"""Real-time webcam frame analysis endpoint (volatile RAM only).

Routes frames through the unified `edge.live_engine.default_live_engine` and
dispatches real ALERT/ADVISORY events to Mission Control, EventStore, and
`/ws/alerts` via `api.events_bridge.dispatch_detection_event`.
"""

from __future__ import annotations

import base64
import collections
import logging
import math
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from api.auth_guard import verify_deployment_token
from api.events_bridge import dispatch_detection_event
from edge.live_engine import SENSITIVITY_PRESETS, default_live_engine

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/webcam",
    tags=["webcam"],
    dependencies=[Depends(verify_deployment_token)],
)

DEFAULT_MODEL_PATH = (
    "models/yolov8n-pose.pt"
    if Path("models/yolov8n-pose.pt").exists()
    else "yolov8n-pose.pt"
)

_stream_lock = threading.Lock()
_pipeline_lock = threading.Lock()
_active_stream_camera: int | None = None

_cached_pose: Any = None
_camera_pipelines: Dict[str, Tuple[Any, Any]] = {}
_latencies_ms: Deque[float] = collections.deque(maxlen=200)
_input_ts: Deque[float] = collections.deque(maxlen=60)
_processed_ts: Deque[float] = collections.deque(maxlen=60)

_last_frame_stats: Dict[str, Any] = {
    "frames_received": 0,
    "frames_processed": 0,
    "frames_dropped": 0,
    "inference_errors": 0,
    "last_tier": "NONE",
    "last_severity": "NONE",
    "last_status": "IDLE",
    "last_k_score": 0.0,
    "last_s_score": 0.0,
    "last_motion_score": 0.0,
    "last_latency_ms": 0.0,
    "p50_latency_ms": 0.0,
    "p95_latency_ms": 0.0,
    "input_fps": 0.0,
    "processed_fps": 0.0,
    "last_timestamp_utc": None,
    "audio_available": False,
    "model_available": False,
    "fallback_active": False,
    "detection_mode": "idle",
    "model_path": DEFAULT_MODEL_PATH,
    "last_incident_id": None,
    "last_event_id": None,
    "last_error": None,
}


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


def _compute_fps(timestamps: Deque[float]) -> float:
    if len(timestamps) < 2:
        return 0.0
    span = timestamps[-1] - timestamps[0]
    if span <= 0:
        return 0.0
    return round((len(timestamps) - 1) / span, 2)


def _get_or_create_pipeline(camera_id: str) -> Tuple[Any, Any, Any]:
    """Return cached (pose, kinematics, fusion) instances for camera_id."""
    global _cached_pose
    from edge.fusion import FusionGate
    from edge.kinematics import KinematicsEngine
    from edge.pose import PoseEstimator

    with _pipeline_lock:
        if _cached_pose is None:
            _cached_pose = PoseEstimator(model_path=DEFAULT_MODEL_PATH)
        if camera_id not in _camera_pipelines:
            _camera_pipelines[camera_id] = (KinematicsEngine(), FusionGate())
        kin, fusion = _camera_pipelines[camera_id]
        return _cached_pose, kin, fusion


def _persist_incident(
    camera_id: str,
    tier: str,
    k_score: float,
    s_score: float,
    persons_detected: int,
    latency_ms: float,
    reason: str,
    source_type: str = "webcam",
    severity: str = "MEDIUM",
    motion_score: float = 0.0,
    bboxes: Optional[list] = None,
    detection_mode: str = "yolov8_pose",
    audio_mode: str = "none",
    fallback_active: bool = False,
) -> Optional[str]:
    """Persist a real ALERT/ADVISORY detection to Mission Control SQLite store & WS."""
    if tier not in ("ALERT", "ADVISORY"):
        return None
    try:
        res = dispatch_detection_event(
            camera_id=camera_id,
            tier=tier,
            source_type=source_type,
            severity=severity,
            k_score=k_score,
            s_score=s_score,
            motion_score=motion_score,
            persons_detected=persons_detected,
            bboxes=bboxes,
            latency_ms=latency_ms,
            reason=reason,
            detection_mode=detection_mode,
            audio_mode=audio_mode,
            fallback_active=fallback_active,
        )
        return res.get("incident_id")
    except Exception as exc:
        logger.error("Failed to persist webcam incident: %s", exc)
        return None


def _is_model_available(pose: Any) -> bool:
    if hasattr(pose, "is_available"):
        return bool(pose.is_available)
    return getattr(pose, "_model", None) is not None


@router.get("/status")
def webcam_status() -> Dict[str, Any]:
    """Report real webcam stream state and last measured processing statistics."""
    with _stream_lock:
        lats = list(_latencies_ms)
        avg_lat = round(sum(lats) / len(lats), 2) if lats else 0.0
        return {
            "active": _active_stream_camera is not None,
            "active_camera_index": _active_stream_camera,
            "privacy_mode": "VOLATILE_RAM_ONLY",
            "raw_footage_persisted": False,
            "avg_latency_ms": avg_lat,
            "p50_latency_ms": _last_frame_stats.get("p50_latency_ms", 0.0),
            "p95_latency_ms": _last_frame_stats.get("p95_latency_ms", 0.0),
            "stats": dict(_last_frame_stats),
            "engine_config": default_live_engine.get_config(),
            "latency_percentiles": compute_latency_percentiles(lats),
        }


@router.get("/telemetry")
def webcam_telemetry(camera_id: Optional[str] = None) -> Dict[str, Any]:
    """Return latest per-source debug telemetry from the unified engine."""
    tel = default_live_engine.get_telemetry(camera_id=camera_id)
    sources = ({camera_id: tel} if tel else {}) if camera_id is not None else tel
    return {
        "config": default_live_engine.get_config(),
        "sources": sources,
        "stats": dict(_last_frame_stats),
    }


class EngineConfigIn(BaseModel):
    sensitivity: Optional[str] = None
    k_threshold: Optional[float] = None
    s_threshold: Optional[float] = None
    cooldown_s: Optional[float] = None


@router.get("/config")
def get_engine_config() -> Dict[str, Any]:
    return {
        "config": default_live_engine.get_config(),
        "presets": list(SENSITIVITY_PRESETS.keys()),
    }


@router.post("/config")
def update_engine_config(body: EngineConfigIn) -> Dict[str, Any]:
    """Update default live-detection sensitivity, thresholds, and cooldown."""
    if body.sensitivity is not None and body.sensitivity.lower() not in SENSITIVITY_PRESETS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown sensitivity '{body.sensitivity}'. Valid: {', '.join(SENSITIVITY_PRESETS)}",
        )
    updated = default_live_engine.configure(
        sensitivity=body.sensitivity,
        k_threshold=body.k_threshold,
        s_threshold=body.s_threshold,
        cooldown_s=body.cooldown_s,
    )
    return {"status": "ok", "config": updated}


def compute_latency_percentiles(samples_ms: list[float]) -> Dict[str, Any]:
    """Compute p50/p95 latency from monotonic durations.

    Rejects negative, NaN, and infinite values. Returns INSUFFICIENT_SAMPLE_SIZE
    when fewer than 2 valid samples exist.
    """
    valid = sorted(
        float(v) for v in samples_ms if math.isfinite(v) and v >= 0.0
    )
    if len(valid) < 2:
        return {
            "sample_count": len(valid),
            "p50_ms": "INSUFFICIENT_SAMPLE_SIZE",
            "p95_ms": "INSUFFICIENT_SAMPLE_SIZE",
        }
    n = len(valid)
    p50 = valid[n // 2]
    p95 = valid[min(n - 1, int(0.95 * (n - 1)))]
    return {"sample_count": n, "p50_ms": round(p50, 2), "p95_ms": round(p95, 2)}


@router.post("/reset-session")
def reset_webcam_session() -> Dict[str, Any]:
    """Reset webcam session metrics and latency samples for a fresh session."""
    default_live_engine.reset_source()
    with _stream_lock:
        _latencies_ms.clear()
        _input_ts.clear()
        _processed_ts.clear()
        _last_frame_stats["frames_received"] = 0
        _last_frame_stats["frames_processed"] = 0
        _last_frame_stats["frames_dropped"] = 0
        _last_frame_stats["inference_errors"] = 0
        _last_frame_stats["last_tier"] = "NONE"
        _last_frame_stats["last_severity"] = "NONE"
        _last_frame_stats["last_k_score"] = None
        _last_frame_stats["last_motion_score"] = 0.0
        _last_frame_stats["last_latency_ms"] = None
        _last_frame_stats["p50_latency_ms"] = 0.0
        _last_frame_stats["p95_latency_ms"] = 0.0
        _last_frame_stats["input_fps"] = 0.0
        _last_frame_stats["processed_fps"] = 0.0
        _last_frame_stats["last_timestamp_utc"] = None
        _last_frame_stats["last_error"] = None
    return {"status": "reset", "latency_percentiles": compute_latency_percentiles([])}


class WebcamFrameIn(BaseModel):
    frame_b64: str
    audio_score: float = 0.0
    camera_id: str = "webcam-0"
    source_type: str = "webcam"
    sensitivity: Optional[str] = None
    use_motion_fallback: bool = False
    k_threshold: Optional[float] = None
    s_threshold: Optional[float] = None
    cooldown_s: Optional[float] = None
    audio_mode: str = "none"


@router.post("/analyze-frame")
def analyze_webcam_frame(body: WebcamFrameIn) -> Dict[str, Any]:
    """Decode a base64 JPEG frame in volatile RAM and run the unified detection engine."""
    t0 = time.perf_counter()
    now_mono = time.monotonic()
    with _stream_lock:
        _last_frame_stats["frames_received"] += 1
        _input_ts.append(now_mono)
        _last_frame_stats["input_fps"] = _compute_fps(_input_ts)

    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["last_status"] = "DEPENDENCY_UNAVAILABLE"
            _last_frame_stats["last_error"] = str(exc)
        raise HTTPException(
            status_code=501,
            detail=f"Webcam inference requires local cv2/ultralytics/torch ({exc}).",
        )

    raw_b64 = body.frame_b64.split(",")[-1]
    try:
        img_bytes = base64.b64decode(raw_b64)
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except Exception as exc:
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["last_status"] = "INVALID_FRAME"
            _last_frame_stats["last_error"] = str(exc)
        raise HTTPException(status_code=400, detail=f"Invalid image payload: {exc}")

    if frame is None:
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["last_status"] = "INVALID_FRAME"
            _last_frame_stats["last_error"] = "Could not decode image frame"
        raise HTTPException(status_code=400, detail="Could not decode image frame")

    try:
        pose, kin, fusion = _get_or_create_pipeline(body.camera_id)
    except ImportError as exc:
        if not body.use_motion_fallback:
            with _stream_lock:
                _last_frame_stats["frames_dropped"] += 1
                _last_frame_stats["model_available"] = False
                _last_frame_stats["last_status"] = "MODEL_UNAVAILABLE"
                _last_frame_stats["last_tier"] = "MODEL_UNAVAILABLE"
                _last_frame_stats["last_error"] = str(exc)
            raise HTTPException(
                status_code=501,
                detail=f"Webcam inference requires local cv2/ultralytics/torch ({exc}).",
            )
        pose, kin, fusion = None, None, None

    ts_utc = datetime.now(timezone.utc).isoformat()
    model_avail = pose is not None and _is_model_available(pose)

    try:
        result = default_live_engine.process_frame(
            frame,
            camera_id=body.camera_id,
            source_type=body.source_type,
            pose=pose,
            kin=kin,
            fusion=fusion,
            audio_score=body.audio_score,
            audio_mode=body.audio_mode if body.audio_score > 0.0 else "none",
            use_motion_fallback=body.use_motion_fallback,
            sensitivity=body.sensitivity,
            k_threshold=body.k_threshold,
            s_threshold=body.s_threshold,
            cooldown_s=body.cooldown_s,
            model_available=model_avail,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        logger.error("Webcam inference exception: %s", exc)
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["inference_errors"] += 1
            _last_frame_stats["last_status"] = "INFERENCE_ERROR"
            _last_frame_stats["last_tier"] = "ERROR"
            _last_frame_stats["last_latency_ms"] = latency_ms
            _last_frame_stats["last_timestamp_utc"] = ts_utc
            _last_frame_stats["last_error"] = str(exc)
        raise HTTPException(
            status_code=500,
            detail=f"Webcam inference failed: {exc}",
        )

    if result["status"] == "MODEL_UNAVAILABLE":
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["model_available"] = False
            _last_frame_stats["fallback_active"] = False
            _last_frame_stats["detection_mode"] = "model_unavailable"
            _last_frame_stats["last_status"] = "MODEL_UNAVAILABLE"
            _last_frame_stats["last_tier"] = "MODEL_UNAVAILABLE"
            _last_frame_stats["last_latency_ms"] = result["latency_ms"]
            _last_frame_stats["last_timestamp_utc"] = result["timestamp_utc"]
            _last_frame_stats["last_error"] = result.get("error")
        result["incident_id"] = None
        result["event_id"] = None
        return result

    incident_id: Optional[str] = None
    event_id: Optional[str] = None
    emitted_event: Optional[Dict[str, Any]] = None
    if result["tier"] in ("ALERT", "ADVISORY"):
        dispatched = dispatch_detection_event(
            camera_id=body.camera_id,
            tier=result["tier"],
            source_type=body.source_type,
            severity=result.get("severity", "MEDIUM"),
            k_score=float(result.get("k_score") or 0.0),
            s_score=float(result.get("s_score") or 0.0),
            motion_score=float(result.get("motion_score") or 0.0),
            persons_detected=int(result.get("persons_detected") or 0),
            bboxes=result.get("bboxes") or [],
            latency_ms=float(result.get("latency_ms") or 0.0),
            reason=result.get("reason", ""),
            detection_mode=result.get("detection_mode", "yolov8_pose"),
            audio_mode=result.get("audio_mode", "none"),
            fallback_active=bool(result.get("fallback_active", False)),
        )
        incident_id = dispatched.get("incident_id")
        event_id = dispatched.get("event_id")
        emitted_event = dispatched.get("event")

    latency_ms = float(result["latency_ms"])
    with _stream_lock:
        _latencies_ms.append(latency_ms)
        _processed_ts.append(time.monotonic())
        lat_list = list(_latencies_ms)
        _last_frame_stats["frames_processed"] += 1
        _last_frame_stats["model_available"] = bool(result["model_available"])
        _last_frame_stats["fallback_active"] = bool(result["fallback_active"])
        _last_frame_stats["detection_mode"] = result["detection_mode"]
        _last_frame_stats["last_status"] = "OK"
        _last_frame_stats["last_tier"] = result["tier"]
        _last_frame_stats["last_severity"] = result.get("severity", "NONE")
        _last_frame_stats["last_k_score"] = result["k_score"]
        _last_frame_stats["last_s_score"] = result["s_score"]
        _last_frame_stats["last_motion_score"] = result.get("motion_score", 0.0)
        _last_frame_stats["last_latency_ms"] = latency_ms
        _last_frame_stats["p50_latency_ms"] = _percentile(lat_list, 50)
        _last_frame_stats["p95_latency_ms"] = _percentile(lat_list, 95)
        _last_frame_stats["processed_fps"] = _compute_fps(_processed_ts)
        _last_frame_stats["last_timestamp_utc"] = result["timestamp_utc"]
        _last_frame_stats["audio_available"] = bool(result["audio_available"])
        _last_frame_stats["last_error"] = None
        if incident_id:
            _last_frame_stats["last_incident_id"] = incident_id
        if event_id:
            _last_frame_stats["last_event_id"] = event_id

    result["incident_id"] = incident_id
    result["event_id"] = event_id
    if emitted_event is not None:
        result["event"] = {k: v for k, v in emitted_event.items() if not k.startswith("_")}
    return result


@router.get("/stream")
def stream_local_webcam(
    camera: int = 0,
    sensitivity: str = "medium",
    use_motion_fallback: bool = True,
) -> StreamingResponse:
    """Stream local OpenCV webcam as MJPEG through the unified detection engine."""
    global _active_stream_camera
    try:
        import cv2
    except ImportError as exc:
        raise HTTPException(
            status_code=501,
            detail=f"Webcam stream requires local cv2/ultralytics/torch ({exc}).",
        )

    with _stream_lock:
        if _active_stream_camera is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Webcam stream already active on camera index {_active_stream_camera}.",
            )
        _active_stream_camera = camera

    cap = cv2.VideoCapture(camera)
    if not cap.isOpened():
        cap.release()
        with _stream_lock:
            if _active_stream_camera == camera:
                _active_stream_camera = None
        raise HTTPException(
            status_code=503,
            detail=f"Camera index {camera} could not be opened on this host.",
        )

    pose, kin, fusion = None, None, None
    try:
        pose, kin, fusion = _get_or_create_pipeline(f"stream-{camera}")
    except Exception as exc:
        if not use_motion_fallback:
            cap.release()
            with _stream_lock:
                if _active_stream_camera == camera:
                    _active_stream_camera = None
            raise HTTPException(status_code=501, detail=f"Pipeline init failed: {exc}")

    def _gen():
        global _active_stream_camera
        cam_id = f"stream-{camera}"
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                result = default_live_engine.process_frame(
                    frame,
                    camera_id=cam_id,
                    source_type="webcam",
                    pose=pose,
                    kin=kin,
                    fusion=fusion,
                    use_motion_fallback=use_motion_fallback,
                    sensitivity=sensitivity,
                )
                tier = result["tier"]
                score = result.get("k_score") if result.get("k_score") is not None else 0.0
                mode_tag = "FALLBACK" if result.get("fallback_active") else "POSE"
                color = (0, 0, 255) if tier == "ALERT" else ((0, 165, 255) if tier == "ADVISORY" else (0, 255, 0))
                for box in result.get("bboxes") or []:
                    x1, y1, x2, y2 = [int(v) for v in box[:4]]
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(
                    frame,
                    f"SurakshaEdge [{mode_tag}] | {tier} | S={score:.2f}",
                    (16, 36),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    color,
                    2,
                )
                if tier in ("ALERT", "ADVISORY"):
                    dispatch_detection_event(
                        camera_id=cam_id,
                        tier=tier,
                        source_type="webcam",
                        severity=result.get("severity", "MEDIUM"),
                        k_score=float(score),
                        s_score=float(result.get("s_score") or 0.0),
                        motion_score=float(result.get("motion_score") or 0.0),
                        persons_detected=int(result.get("persons_detected") or 0),
                        bboxes=result.get("bboxes") or [],
                        latency_ms=float(result.get("latency_ms") or 0.0),
                        reason=result.get("reason", ""),
                        detection_mode=result.get("detection_mode", "yolov8_pose"),
                        fallback_active=bool(result.get("fallback_active", False)),
                    )
                with _stream_lock:
                    _latencies_ms.append(float(result["latency_ms"]))
                    lat_list = list(_latencies_ms)
                    _last_frame_stats["frames_processed"] += 1
                    _last_frame_stats["last_status"] = result["status"]
                    _last_frame_stats["last_tier"] = tier
                    _last_frame_stats["last_severity"] = result.get("severity", "NONE")
                    _last_frame_stats["last_k_score"] = result["k_score"]
                    _last_frame_stats["last_motion_score"] = result.get("motion_score", 0.0)
                    _last_frame_stats["last_latency_ms"] = result["latency_ms"]
                    _last_frame_stats["p50_latency_ms"] = _percentile(lat_list, 50)
                    _last_frame_stats["p95_latency_ms"] = _percentile(lat_list, 95)
                    _last_frame_stats["last_timestamp_utc"] = result["timestamp_utc"]
                    _last_frame_stats["model_available"] = bool(result["model_available"])
                    _last_frame_stats["fallback_active"] = bool(result["fallback_active"])
                    _last_frame_stats["detection_mode"] = result["detection_mode"]
                ok_jpg, buf = cv2.imencode(".jpg", frame)
                if not ok_jpg:
                    continue
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
                )
        finally:
            cap.release()
            with _stream_lock:
                if _active_stream_camera == camera:
                    _active_stream_camera = None

    return StreamingResponse(
        _gen(), media_type="multipart/x-mixed-replace; boundary=frame"
    )
