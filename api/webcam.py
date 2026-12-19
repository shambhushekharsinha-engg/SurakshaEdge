"""Real-time webcam frame analysis endpoint (volatile RAM only)."""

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
    "model_path": DEFAULT_MODEL_PATH,
    "last_incident_id": None,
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
) -> Optional[str]:
    """Persist a real ALERT/ADVISORY detection to Mission Control SQLite store."""
    if tier not in ("ALERT", "ADVISORY"):
        return None
    try:
        from api.mission_control import IncidentCreateRequest, _default_store

        req = IncidentCreateRequest(
            alert_tier=tier,
            category="live_webcam_detection",
            vision_result=f"persons={persons_detected}, K_t={k_score:.4f}",
            audio_result=f"S_t={s_score:.4f}" if s_score > 0.0 else "UNAVAILABLE",
            audio_model_type="external_score" if s_score > 0.0 else "none",
            fusion_decision=tier,
            reason=reason
            or f"Live webcam {tier}: camera={camera_id}, K_t={k_score:.4f}, S_t={s_score:.4f}",
            missing_modalities=[] if s_score > 0.0 else ["audio"],
            latency_ms=latency_ms,
            is_simulated=False,
        )
        inc = _default_store.create_incident(req)
        return str(inc["incident_id"])
    except Exception as exc:
        logger.error("Failed to persist webcam incident: %s", exc)
        return None


def _is_model_available(pose: Any) -> bool:
    if hasattr(pose, "is_available"):
        return bool(pose.is_available)
    return getattr(pose, "_model", None) is not None


def _extract_k_score(k_res: Any) -> float:
    if k_res is None:
        return 0.0
    if hasattr(k_res, "K_t"):
        return float(k_res.K_t)
    if hasattr(k_res, "k_t"):
        return float(k_res.k_t)
    return 0.0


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
            "latency_percentiles": compute_latency_percentiles(lats),
        }


def compute_latency_percentiles(samples_ms: list[float]) -> Dict[str, Any]:
    """Compute p50/p95 latency from monotonic durations.

    Rejects negative, NaN, and infinite values. Returns INSUFFICIENT_SAMPLE_SIZE
    when fewer than 2 valid samples exist.
    """
    import math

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
    with _stream_lock:
        _latencies_ms.clear()
        _input_ts.clear()
        _processed_ts.clear()
        _last_frame_stats["frames_received"] = 0
        _last_frame_stats["frames_processed"] = 0
        _last_frame_stats["frames_dropped"] = 0
        _last_frame_stats["inference_errors"] = 0
        _last_frame_stats["last_k_score"] = None
        _last_frame_stats["last_latency_ms"] = None
        _last_frame_stats["p50_latency_ms"] = 0.0
        _last_frame_stats["p95_latency_ms"] = 0.0
        _last_frame_stats["input_fps"] = 0.0
        _last_frame_stats["processed_fps"] = 0.0
        _last_frame_stats["last_timestamp_utc"] = None
    return {"status": "reset", "latency_percentiles": compute_latency_percentiles([])}


class WebcamFrameIn(BaseModel):
    frame_b64: str
    audio_score: float = 0.0
    camera_id: str = "webcam-0"


@router.post("/analyze-frame")
def analyze_webcam_frame(body: WebcamFrameIn) -> Dict[str, Any]:
    """Decode a base64 JPEG frame in volatile RAM and run pose + kinematics + fusion."""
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
        raise HTTPException(status_code=400, detail=f"Invalid image payload: {exc}")

    if frame is None:
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["last_status"] = "INVALID_FRAME"
        raise HTTPException(status_code=400, detail="Could not decode image frame")

    try:
        pose, kin, fusion = _get_or_create_pipeline(body.camera_id)
    except ImportError as exc:
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["model_available"] = False
            _last_frame_stats["last_status"] = "MODEL_UNAVAILABLE"
            _last_frame_stats["last_tier"] = "MODEL_UNAVAILABLE"
        raise HTTPException(
            status_code=501,
            detail=f"Webcam inference requires local cv2/ultralytics/torch ({exc}).",
        )

    ts_utc = datetime.now(timezone.utc).isoformat()
    if not _is_model_available(pose):
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        with _stream_lock:
            _last_frame_stats["frames_dropped"] += 1
            _last_frame_stats["model_available"] = False
            _last_frame_stats["last_status"] = "MODEL_UNAVAILABLE"
            _last_frame_stats["last_tier"] = "MODEL_UNAVAILABLE"
            _last_frame_stats["last_latency_ms"] = latency_ms
            _last_frame_stats["last_timestamp_utc"] = ts_utc
        return {
            "camera_id": body.camera_id,
            "status": "MODEL_UNAVAILABLE",
            "tier": "MODEL_UNAVAILABLE",
            "model_available": False,
            "error": "Pose model is unavailable; refusing to report a safe result.",
            "k_score": None,
            "s_score": round(max(0.0, min(1.0, float(body.audio_score))), 4),
            "persons_detected": 0,
            "incident_id": None,
            "latency_ms": latency_ms,
            "timestamp_utc": ts_utc,
            "audio_available": bool(body.audio_score > 0.0),
            "privacy_note": "volatile_ram_only",
        }

    ts_ns = time.monotonic_ns()
    try:
        poses = pose.predict(frame, ts_ns)
        k_res = kin.update(poses, ts_ns) if poses else None
        k_score = _extract_k_score(k_res)
        s_score = max(0.0, min(1.0, float(body.audio_score)))
        k_flag = bool(getattr(kin, "flag", False)) or bool(k_score >= 0.62)
        s_flag = bool(s_score >= 0.70)
        track_ids = [int(getattr(t, "track_id", -1)) for t in (poses or [])]
        decision = fusion.update(
            k_flag=k_flag,
            s_flag=s_flag,
            K_t=k_score,
            S_t=s_score,
            ts_ns=ts_ns,
            track_ids=track_ids,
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
        raise HTTPException(
            status_code=500,
            detail=f"Webcam inference failed: {exc}",
        )

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    persons_detected = len(poses) if poses else 0
    incident_id = _persist_incident(
        camera_id=body.camera_id,
        tier=decision.tier,
        k_score=k_score,
        s_score=s_score,
        persons_detected=persons_detected,
        latency_ms=latency_ms,
        reason=getattr(decision, "reason", ""),
    )

    with _stream_lock:
        _latencies_ms.append(latency_ms)
        _processed_ts.append(time.monotonic())
        lat_list = list(_latencies_ms)
        _last_frame_stats["frames_processed"] += 1
        _last_frame_stats["model_available"] = True
        _last_frame_stats["last_status"] = "OK"
        _last_frame_stats["last_tier"] = decision.tier
        _last_frame_stats["last_k_score"] = round(k_score, 4)
        _last_frame_stats["last_s_score"] = round(s_score, 4)
        _last_frame_stats["last_latency_ms"] = latency_ms
        _last_frame_stats["p50_latency_ms"] = _percentile(lat_list, 50)
        _last_frame_stats["p95_latency_ms"] = _percentile(lat_list, 95)
        _last_frame_stats["processed_fps"] = _compute_fps(_processed_ts)
        _last_frame_stats["last_timestamp_utc"] = ts_utc
        _last_frame_stats["audio_available"] = bool(s_score > 0.0)
        if incident_id:
            _last_frame_stats["last_incident_id"] = incident_id

    return {
        "camera_id": body.camera_id,
        "status": "OK",
        "tier": decision.tier,
        "model_available": True,
        "k_score": round(k_score, 4),
        "s_score": round(s_score, 4),
        "persons_detected": persons_detected,
        "incident_id": incident_id,
        "latency_ms": latency_ms,
        "timestamp_utc": ts_utc,
        "audio_available": bool(s_score > 0.0),
        "reason": getattr(decision, "reason", ""),
        "privacy_note": "volatile_ram_only",
    }


@router.get("/stream")
def stream_local_webcam(camera: int = 0) -> StreamingResponse:
    """Stream local OpenCV webcam as MJPEG with live pose + kinematics + fusion overlay."""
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

    try:
        pose, kin, fusion = _get_or_create_pipeline(f"stream-{camera}")
    except Exception as exc:
        cap.release()
        with _stream_lock:
            if _active_stream_camera == camera:
                _active_stream_camera = None
        raise HTTPException(status_code=501, detail=f"Pipeline init failed: {exc}")

    def _gen():
        global _active_stream_camera
        try:
            while True:
                t_frame = time.perf_counter()
                ok, frame = cap.read()
                if not ok:
                    break
                ts_ns = time.monotonic_ns()
                if not _is_model_available(pose):
                    tier = "MODEL_UNAVAILABLE"
                    k_score = 0.0
                    cv2.putText(
                        frame,
                        "SurakshaEdge | MODEL_UNAVAILABLE",
                        (16, 36),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 165, 255),
                        2,
                    )
                else:
                    poses = pose.predict(frame, ts_ns)
                    k_res = kin.update(poses, ts_ns) if poses else None
                    k_score = _extract_k_score(k_res)
                    decision = fusion.update(
                        k_flag=bool(getattr(kin, "flag", False)) or bool(k_score >= 0.62),
                        s_flag=False,
                        K_t=k_score,
                        S_t=0.0,
                        ts_ns=ts_ns,
                    )
                    tier = decision.tier
                    color = (0, 0, 255) if tier == "ALERT" else (0, 255, 0)
                    cv2.putText(
                        frame,
                        f"SurakshaEdge | {tier} | K={k_score:.2f}",
                        (16, 36),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        color,
                        2,
                    )
                    if tier in ("ALERT", "ADVISORY"):
                        _persist_incident(
                            camera_id=f"stream-{camera}",
                            tier=tier,
                            k_score=k_score,
                            s_score=0.0,
                            persons_detected=len(poses) if poses else 0,
                            latency_ms=round((time.perf_counter() - t_frame) * 1000.0, 2),
                            reason=getattr(decision, "reason", ""),
                        )
                latency_ms = round((time.perf_counter() - t_frame) * 1000.0, 2)
                model_avail = _is_model_available(pose)
                with _stream_lock:
                    _latencies_ms.append(latency_ms)
                    lat_list = list(_latencies_ms)
                    if model_avail:
                        _last_frame_stats["frames_processed"] += 1
                        _last_frame_stats["last_status"] = "OK"
                        _last_frame_stats["last_k_score"] = round(k_score, 4)
                    else:
                        _last_frame_stats["frames_dropped"] += 1
                        _last_frame_stats["last_status"] = "MODEL_UNAVAILABLE"
                        _last_frame_stats["last_k_score"] = None
                    _last_frame_stats["last_tier"] = tier
                    _last_frame_stats["last_s_score"] = 0.0
                    _last_frame_stats["last_latency_ms"] = latency_ms
                    _last_frame_stats["p50_latency_ms"] = _percentile(lat_list, 50)
                    _last_frame_stats["p95_latency_ms"] = _percentile(lat_list, 95)
                    _last_frame_stats["last_timestamp_utc"] = datetime.now(
                        timezone.utc
                    ).isoformat()
                    _last_frame_stats["audio_available"] = False
                    _last_frame_stats["model_available"] = model_avail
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
