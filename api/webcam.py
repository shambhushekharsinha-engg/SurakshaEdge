"""Real-time webcam frame analysis endpoint (volatile RAM only)."""

from __future__ import annotations

import base64
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from api.auth_guard import verify_deployment_token

router = APIRouter(prefix="/api/webcam", tags=["webcam"])

_stream_lock = threading.Lock()
_active_stream_camera: int | None = None
_latency_samples: Deque[float] = deque(maxlen=200)
_last_frame_stats: Dict[str, Any] = {
    "frames_processed": 0,
    "last_tier": "NONE",
    "last_k_score": 0.0,
    "last_s_score": 0.0,
    "last_latency_ms": 0.0,
    "last_timestamp_utc": None,
    "audio_available": False,
}


@router.get("/status", dependencies=[Depends(verify_deployment_token)])
def webcam_status() -> Dict[str, Any]:
    """Report real webcam stream state and last measured processing statistics."""
    with _stream_lock:
        samples = sorted(_latency_samples)
        avg_lat = round(sum(samples) / len(samples), 2) if samples else 0.0
        p50_lat = round(samples[len(samples) // 2], 2) if samples else 0.0
        p95_idx = min(len(samples) - 1, int(len(samples) * 0.95)) if samples else 0
        p95_lat = round(samples[p95_idx], 2) if samples else 0.0
        return {
            "active": _active_stream_camera is not None,
            "active_camera_index": _active_stream_camera,
            "avg_latency_ms": avg_lat,
            "p50_latency_ms": p50_lat,
            "p95_latency_ms": p95_lat,
            "privacy_mode": "VOLATILE_RAM_ONLY",
            "raw_footage_persisted": False,
            "stats": dict(_last_frame_stats),
        }


class WebcamFrameIn(BaseModel):
    frame_b64: str
    audio_score: float = 0.0
    camera_id: str = "webcam-0"


@router.post("/analyze-frame", dependencies=[Depends(verify_deployment_token)])
def analyze_webcam_frame(body: WebcamFrameIn) -> Dict[str, Any]:
    """Decode a base64 JPEG frame in volatile RAM and run pose + kinematics + fusion."""
    t0 = time.perf_counter()
    try:
        import cv2
        import numpy as np

        from edge.fusion import FusionGate
        from edge.kinematics import KinematicsEngine
        from edge.pose import PoseEstimator
    except ImportError as exc:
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
        raise HTTPException(status_code=400, detail=f"Invalid image payload: {exc}")

    if frame is None:
        raise HTTPException(status_code=400, detail="Could not decode image frame")

    pose = PoseEstimator()
    kin = KinematicsEngine()
    fusion = FusionGate()

    ts_ns = time.monotonic_ns()
    poses = pose.predict(frame, ts_ns)
    k_res = kin.update(poses, ts_ns) if poses else None
    k_score = float(getattr(k_res, "k_t", 0.0)) if k_res is not None else 0.0
    s_score = max(0.0, min(1.0, float(body.audio_score)))
    k_flag = bool(k_score >= 0.62)
    s_flag = bool(s_score >= 0.70)
    decision = fusion.update(
        k_flag=k_flag, s_flag=s_flag, K_t=k_score, S_t=s_score, ts_ns=ts_ns
    )
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    ts_utc = datetime.now(timezone.utc).isoformat()
    with _stream_lock:
        _last_frame_stats["frames_processed"] += 1
        _last_frame_stats["last_tier"] = decision.tier
        _last_frame_stats["last_k_score"] = round(k_score, 4)
        _last_frame_stats["last_s_score"] = round(s_score, 4)
        _last_frame_stats["last_latency_ms"] = latency_ms
        _last_frame_stats["last_timestamp_utc"] = ts_utc
        _last_frame_stats["audio_available"] = bool(s_score > 0.0)

    return {
        "camera_id": body.camera_id,
        "tier": decision.tier,
        "k_score": round(k_score, 4),
        "s_score": round(s_score, 4),
        "persons_detected": len(poses) if poses else 0,
        "latency_ms": latency_ms,
        "timestamp_utc": ts_utc,
        "audio_available": bool(s_score > 0.0),
        "privacy_note": "volatile_ram_only",
    }


@router.get("/stream")
def stream_local_webcam(camera: int = 0) -> StreamingResponse:
    """Stream local OpenCV webcam as MJPEG with live pose + kinematics + fusion overlay."""
    global _active_stream_camera
    try:
        import cv2

        from edge.fusion import FusionGate
        from edge.kinematics import KinematicsEngine
        from edge.pose import PoseEstimator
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

    def _gen():
        global _active_stream_camera
        cap = cv2.VideoCapture(camera)
        if not cap.isOpened():
            with _stream_lock:
                if _active_stream_camera == camera:
                    _active_stream_camera = None
            return
        pose = PoseEstimator()
        kin = KinematicsEngine()
        fusion = FusionGate()
        try:
            while True:
                t_frame = time.perf_counter()
                ok, frame = cap.read()
                if not ok:
                    break
                ts_ns = time.monotonic_ns()
                poses = pose.predict(frame, ts_ns)
                k_res = kin.update(poses, ts_ns) if poses else None
                k_score = float(getattr(k_res, "k_t", 0.0)) if k_res is not None else 0.0
                decision = fusion.update(
                    k_flag=bool(k_score >= 0.62),
                    s_flag=False,
                    K_t=k_score,
                    S_t=0.0,
                    ts_ns=ts_ns,
                )
                latency_ms = round((time.perf_counter() - t_frame) * 1000.0, 2)
                with _stream_lock:
                    _last_frame_stats["frames_processed"] += 1
                    _last_frame_stats["last_tier"] = decision.tier
                    _last_frame_stats["last_k_score"] = round(k_score, 4)
                    _last_frame_stats["last_s_score"] = 0.0
                    _last_frame_stats["last_latency_ms"] = latency_ms
                    _last_frame_stats["last_timestamp_utc"] = datetime.now(timezone.utc).isoformat()
                    _last_frame_stats["audio_available"] = False
                color = (0, 0, 255) if decision.tier == "ALERT" else (0, 255, 0)
                cv2.putText(
                    frame,
                    f"SurakshaEdge | {decision.tier} | K={k_score:.2f}",
                    (16, 36),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    color,
                    2,
                )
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

    return StreamingResponse(_gen(), media_type="multipart/x-mixed-replace; boundary=frame")
