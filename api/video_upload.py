"""Phase 0.16: Safe local video upload and inspection endpoint.

Uses server-generated temporary filenames, strict extension and size limits,
path-traversal protection, and guaranteed cleanup via TemporaryDirectory.
"""

from __future__ import annotations

import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from api.auth_guard import verify_deployment_token
from api.url_safety import validate_and_classify_url
from edge.pyav_adapter import inspect_media_pyav

router = APIRouter(
    prefix="/api/video",
    tags=["video-inspection"],
    dependencies=[Depends(verify_deployment_token)],
)

ALLOWED_EXTENSIONS = (".mp4", ".mov", ".mkv", ".avi", ".webm")
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB


def run_video_frame_inspection(
    media_path: Path, sample_every: int = 15, max_frames: int = 10
) -> Dict[str, Any]:
    """Decode sampled frames from a video and run existing inference pipeline if available."""
    try:
        import cv2
    except ImportError as exc:
        return {
            "inspection_status": "DECODER_UNAVAILABLE",
            "sampled_frames": 0,
            "findings": [],
            "peak_k_score": 0.0,
            "peak_tier": "NONE",
            "error": str(exc),
        }

    cap = cv2.VideoCapture(str(media_path))
    if not cap.isOpened():
        return {
            "inspection_status": "DECODE_FAILED",
            "sampled_frames": 0,
            "findings": [],
            "peak_k_score": 0.0,
            "peak_tier": "NONE",
        }

    findings = []
    peak_k = 0.0
    peak_tier = "NONE"
    sampled = 0
    idx = 0
    try:
        from edge.fusion import FusionGate
        from edge.kinematics import KinematicsEngine
        from edge.pose import PoseEstimator

        pose = PoseEstimator()
        kin = KinematicsEngine()
        fusion = FusionGate()
        has_pipeline = True
    except Exception:
        has_pipeline = False

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        while sampled < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % max(1, sample_every) == 0:
                ts_ms = round((idx / fps) * 1000.0, 2) if fps > 0 else 0.0
                if has_pipeline:
                    ts_ns = int(ts_ms * 1_000_000)
                    poses = pose.predict(frame, ts_ns)
                    k_res = kin.update(poses, ts_ns) if poses else None
                    k_score = float(getattr(k_res, "K_t", getattr(k_res, "k_t", 0.0))) if k_res is not None else 0.0
                    decision = fusion.update(
                        k_flag=bool(k_score >= 0.62),
                        s_flag=False,
                        K_t=k_score,
                        S_t=0.0,
                        ts_ns=ts_ns,
                    )
                    if k_score > peak_k:
                        peak_k = k_score
                    if decision.tier == "ALERT" or (decision.tier == "ADVISORY" and peak_tier != "ALERT"):
                        peak_tier = decision.tier
                    findings.append({"timestamp_ms": ts_ms, "k_score": round(k_score, 4), "tier": decision.tier})
                else:
                    findings.append({"timestamp_ms": ts_ms, "tier": "UNAVAILABLE"})
                sampled += 1
            idx += 1
    finally:
        cap.release()

    return {
        "inspection_status": "INSPECTION_COMPLETED" if has_pipeline else "DECODED_PIPELINE_UNAVAILABLE",
        "sampled_frames": sampled,
        "findings": findings,
        "peak_k_score": round(peak_k, 4),
        "peak_tier": peak_tier,
    }


def inspect_uploaded_bytes(filename: str, payload: bytes) -> Dict[str, Any]:
    """Validate and inspect uploaded video bytes in an auto-cleaned temp directory."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported extension '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )
    if not payload:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 100 MB limit")

    inspection_id = f"INSP-{uuid.uuid4().hex[:8].upper()}"
    with tempfile.TemporaryDirectory() as tmpdir:
        safe_path = Path(tmpdir) / f"{inspection_id}{ext}"
        safe_path.write_bytes(payload)
        res = inspect_media_pyav(safe_path)
        frame_report = (
            run_video_frame_inspection(safe_path)
            if (not res.corrupt and res.video_available)
            else None
        )
    cleanup_verified = not safe_path.exists()

    return {
        "inspection_id": inspection_id,
        "extension": ext,
        "size_bytes": len(payload),
        "backend": res.backend,
        "corrupt": res.corrupt,
        "video_available": res.video_available,
        "audio_available": res.audio_available,
        "duration_seconds": res.duration_seconds,
        "width": res.width,
        "height": res.height,
        "fps": res.fps,
        "streams": res.streams,
        "error": res.error,
        "frame_inspection": frame_report,
        "cleanup_verified": cleanup_verified,
    }


@router.post("/inspect-upload")
async def api_inspect_upload(file: UploadFile = File(...)) -> Dict[str, Any]:
    payload = await file.read()
    return inspect_uploaded_bytes(file.filename or "upload.mp4", payload)


class UrlValidateIn(BaseModel):
    url: str


@router.post("/validate-url")
def api_validate_url(body: UrlValidateIn) -> Dict[str, Any]:
    """Classify and SSRF-check a URL before media inspection."""
    res = validate_and_classify_url(body.url)
    return {
        "url": body.url,
        "allowed": res.allowed,
        "classification": res.classification,
        "reason": res.reason,
        "stage": "url_validation_only",
    }
