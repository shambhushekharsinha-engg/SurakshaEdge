"""Phase 0.16+: Unified local video upload, external Video URL & stream inspection.

Uses server-generated temporary filenames, strict extension and size limits,
path-traversal protection, SSRF validation, and guaranteed cleanup via
TemporaryDirectory. Routes frames through `edge.live_engine.default_live_engine`
and dispatches real ALERT/ADVISORY events through `api.events_bridge`.
"""

from __future__ import annotations

import logging
import shutil
import subprocess  # nosec B404
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from api.auth_guard import verify_deployment_token
from api.events_bridge import dispatch_detection_event
from api.url_safety import validate_and_classify_url
from edge.live_engine import default_live_engine
from edge.pyav_adapter import inspect_media_pyav

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/video",
    tags=["video-inspection"],
    dependencies=[Depends(verify_deployment_token)],
)

ALLOWED_EXTENSIONS = (".mp4", ".mov", ".mkv", ".avi", ".webm")
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB

_SEVERITY_RANK = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
_TIER_RANK = {"NONE": 0, "MODEL_UNAVAILABLE": 0, "ADVISORY": 1, "ALERT": 2}


def _try_get_pose_pipeline(camera_id: str):
    """Best-effort access to cached pose/kinematics/fusion pipeline."""
    try:
        from api.webcam import _get_or_create_pipeline

        return _get_or_create_pipeline(camera_id)
    except Exception as exc:
        logger.debug("Pose pipeline unavailable for %s: %s", camera_id, exc)
        return None, None, None


def run_video_frame_inspection(
    media_path: Path | str,
    sample_every: int = 10,
    max_frames: int = 24,
    *,
    camera_id: Optional[str] = None,
    source_type: str = "upload",
    sensitivity: Optional[str] = None,
    use_motion_fallback: bool = True,
    cooldown_s: Optional[float] = None,
    dispatch_events: bool = True,
) -> Dict[str, Any]:
    """Decode sampled frames from a video/stream and run the unified detection engine."""
    try:
        import cv2
    except ImportError as exc:
        return {
            "inspection_status": "DECODER_UNAVAILABLE",
            "sampled_frames": 0,
            "findings": [],
            "events_emitted": [],
            "peak_k_score": 0.0,
            "peak_s_score": 0.0,
            "peak_motion_score": 0.0,
            "peak_tier": "NONE",
            "severity": "NONE",
            "model_available": False,
            "fallback_active": False,
            "detection_mode": "decoder_unavailable",
            "error": str(exc),
        }

    src = str(media_path)
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        return {
            "inspection_status": "DECODE_FAILED",
            "sampled_frames": 0,
            "findings": [],
            "events_emitted": [],
            "peak_k_score": 0.0,
            "peak_s_score": 0.0,
            "peak_motion_score": 0.0,
            "peak_tier": "NONE",
            "severity": "NONE",
            "model_available": False,
            "fallback_active": False,
            "detection_mode": "decode_failed",
            "error": "OpenCV could not open video source. Check codec, CORS, auth, or URL reachability.",
        }

    cid = camera_id or f"{source_type}-{uuid.uuid4().hex[:6]}"
    default_live_engine.reset_source(cid)
    pose, kin, fusion = _try_get_pose_pipeline(cid)

    findings: List[Dict[str, Any]] = []
    events_emitted: List[Dict[str, Any]] = []
    peak_k = 0.0
    peak_s = 0.0
    peak_motion = 0.0
    peak_tier = "NONE"
    peak_severity = "NONE"
    first_trigger_s: Optional[float] = None
    last_telemetry: Dict[str, Any] = {}
    detection_mode = "idle"
    model_available = False
    fallback_active = False
    sampled = 0
    idx = 0

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
        if fps <= 0:
            fps = 25.0
        while sampled < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % max(1, sample_every) == 0:
                ts_ms = round((idx / fps) * 1000.0, 2)
                ts_ns = int(ts_ms * 1_000_000)
                result = default_live_engine.process_frame(
                    frame,
                    camera_id=cid,
                    source_type=source_type,
                    pose=pose,
                    kin=kin,
                    fusion=fusion,
                    use_motion_fallback=use_motion_fallback,
                    sensitivity=sensitivity,
                    cooldown_s=cooldown_s,
                    ts_ns=ts_ns,
                )
                detection_mode = result.get("detection_mode", "unknown")
                model_available = bool(result.get("model_available", False))
                fallback_active = bool(result.get("fallback_active", False))
                last_telemetry = result.get("telemetry", {})

                k_val = float(result.get("k_score") or 0.0)
                s_val = float(result.get("s_score") or 0.0)
                m_val = float(result.get("motion_score") or 0.0)
                tier = result.get("tier", "NONE")
                sev = result.get("severity", "NONE")

                peak_k = max(peak_k, k_val)
                peak_s = max(peak_s, s_val)
                peak_motion = max(peak_motion, m_val)
                if _TIER_RANK.get(tier, 0) > _TIER_RANK.get(peak_tier, 0):
                    peak_tier = tier
                if _SEVERITY_RANK.get(sev, 0) > _SEVERITY_RANK.get(peak_severity, 0):
                    peak_severity = sev

                if tier in ("ALERT", "ADVISORY") and first_trigger_s is None:
                    first_trigger_s = round(ts_ms / 1000.0, 2)

                incident_id = None
                event_id = None
                if dispatch_events and tier in ("ALERT", "ADVISORY"):
                    dispatched = dispatch_detection_event(
                        camera_id=cid,
                        tier=tier,
                        source_type=source_type,
                        severity=sev,
                        k_score=k_val,
                        s_score=s_val,
                        motion_score=m_val,
                        persons_detected=int(result.get("persons_detected") or 0),
                        bboxes=result.get("bboxes") or [],
                        latency_ms=float(result.get("latency_ms") or 0.0),
                        reason=result.get("reason", ""),
                        detection_mode=detection_mode,
                        fallback_active=fallback_active,
                    )
                    incident_id = dispatched.get("incident_id")
                    event_id = dispatched.get("event_id")
                    events_emitted.append(
                        {
                            "event_id": event_id,
                            "incident_id": incident_id,
                            "timestamp_s": round(ts_ms / 1000.0, 2),
                            "tier": tier,
                            "severity": sev,
                            "reason": result.get("reason", ""),
                        }
                    )

                findings.append(
                    {
                        "timestamp_ms": ts_ms,
                        "k_score": round(k_val, 4),
                        "motion_score": round(m_val, 4),
                        "tier": tier,
                        "raw_tier": result.get("raw_tier", tier),
                        "severity": sev,
                        "detection_mode": detection_mode,
                        "suppressed_by_cooldown": bool(result.get("suppressed_by_cooldown", False)),
                        "incident_id": incident_id,
                    }
                )
                sampled += 1
            idx += 1
    finally:
        cap.release()
        default_live_engine.reset_source(cid)

    status = "INSPECTION_COMPLETED"
    if detection_mode == "model_unavailable":
        status = "MODEL_UNAVAILABLE"

    return {
        "inspection_status": status,
        "sampled_frames": sampled,
        "findings": findings,
        "events_emitted": events_emitted,
        "peak_k_score": round(peak_k, 4),
        "peak_s_score": round(peak_s, 4),
        "peak_motion_score": round(peak_motion, 4),
        "peak_tier": peak_tier,
        "severity": peak_severity,
        "first_trigger_s": first_trigger_s,
        "detection_mode": detection_mode,
        "model_available": model_available,
        "fallback_active": fallback_active,
        "telemetry": last_telemetry,
    }


def inspect_uploaded_bytes(
    filename: str,
    payload: bytes,
    *,
    sensitivity: Optional[str] = None,
    use_motion_fallback: bool = True,
) -> Dict[str, Any]:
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
            run_video_frame_inspection(
                safe_path,
                camera_id=f"upload-{inspection_id.lower()}",
                source_type="upload",
                sensitivity=sensitivity,
                use_motion_fallback=use_motion_fallback,
            )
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
        "hint": res.hint,
        "stage": "url_validation_only",
    }


class AnalyzeUrlIn(BaseModel):
    url: str = Field(..., min_length=8, max_length=2048)
    max_frames: int = Field(default=60, ge=5, le=300)
    sample_every: int = Field(default=10, ge=1, le=60)
    sensitivity: Optional[str] = None
    use_motion_fallback: bool = True
    cooldown_s: Optional[float] = None
    camera_id: Optional[str] = None


def _resolve_platform_url(url: str, tmpdir: Path) -> tuple[Optional[str], Optional[Dict[str, Any]]]:
    """Download supported watch-page URL via yt-dlp when installed; else return structured fallback."""
    yt_dlp = shutil.which("yt-dlp")
    if not yt_dlp:
        return None, {
            "status": "PLATFORM_EXTRACTOR_UNAVAILABLE",
            "reason": "yt-dlp is not installed on this server; YouTube/watch-page URLs are not raw video streams.",
            "fallback_options": ["upload_file", "direct_mp4_url"],
            "hint": "Download the video locally and upload it in the Local File tab, or supply a direct .mp4/.webm/.m3u8/rtsp URL.",
        }
    out_path = tmpdir / "platform_clip.mp4"
    try:
        proc = subprocess.run(  # nosec B603
            [yt_dlp, "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]", "--no-playlist", "-o", str(out_path), url],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception as exc:
        return None, {
            "status": "PLATFORM_DOWNLOAD_FAILED",
            "reason": str(exc),
            "fallback_options": ["upload_file", "direct_mp4_url"],
        }
    if proc.returncode != 0 or not out_path.exists():
        return None, {
            "status": "PLATFORM_DOWNLOAD_FAILED",
            "reason": (proc.stderr or proc.stdout or "yt-dlp failed")[:300],
            "fallback_options": ["upload_file", "direct_mp4_url"],
        }
    return str(out_path), None


@router.post("/analyze-url")
def analyze_video_url(body: AnalyzeUrlIn) -> Dict[str, Any]:
    """Analyze a direct video URL (.mp4/.webm/.m3u8), RTSP stream, or YouTube URL
    through the unified SurakshaEdge frame-ingestion & alert/advisory engine.
    """
    url = body.url.strip()
    check = validate_and_classify_url(url)
    if not check.allowed:
        return {
            "status": "URL_REJECTED",
            "url": url,
            "allowed": False,
            "classification": check.classification,
            "reason": check.reason,
            "hint": check.hint,
            "fallback_options": ["upload_file", "direct_mp4_url"],
            "frames_analyzed": 0,
            "peak_tier": "NONE",
            "severity": "NONE",
            "peak_k_score": 0.0,
            "peak_s_score": 0.0,
            "peak_motion_score": 0.0,
            "events_emitted": [],
        }

    cid = body.camera_id or f"url-{uuid.uuid4().hex[:6]}"
    with tempfile.TemporaryDirectory() as tmpdir:
        source_arg = url
        if check.classification == "supported_platform_integration":
            resolved, err_payload = _resolve_platform_url(url, Path(tmpdir))
            if err_payload is not None:
                return {
                    "url": url,
                    "allowed": True,
                    "classification": check.classification,
                    "frames_analyzed": 0,
                    "peak_tier": "NONE",
                    "severity": "NONE",
                    "peak_k_score": 0.0,
                    "peak_s_score": 0.0,
                    "peak_motion_score": 0.0,
                    "events_emitted": [],
                    **err_payload,
                }
            source_arg = resolved or url

        report = run_video_frame_inspection(
            source_arg,
            sample_every=body.sample_every,
            max_frames=body.max_frames,
            camera_id=cid,
            source_type="video_url",
            sensitivity=body.sensitivity,
            use_motion_fallback=body.use_motion_fallback,
            cooldown_s=body.cooldown_s,
            dispatch_events=True,
        )

    return {
        "status": "ok" if report["inspection_status"] == "INSPECTION_COMPLETED" else report["inspection_status"],
        "url": url,
        "camera_id": cid,
        "allowed": True,
        "classification": check.classification,
        "hint": check.hint,
        "frames_analyzed": report["sampled_frames"],
        "peak_tier": report["peak_tier"],
        "severity": report["severity"],
        "peak_k_score": report["peak_k_score"],
        "peak_s_score": report["peak_s_score"],
        "peak_motion_score": report["peak_motion_score"],
        "first_trigger_s": report.get("first_trigger_s"),
        "detection_mode": report.get("detection_mode"),
        "model_available": report.get("model_available", False),
        "fallback_active": report.get("fallback_active", False),
        "audio_mode": "none",
        "events_emitted": report.get("events_emitted", []),
        "findings": report.get("findings", []),
        "telemetry": report.get("telemetry", {}),
        "error": report.get("error"),
    }


@router.get("/stream-url")
def stream_video_url(
    url: str,
    sensitivity: str = "medium",
    use_motion_fallback: bool = True,
    max_frames: int = 600,
) -> StreamingResponse:
    """Server-side MJPEG proxy stream for a validated external video/RTSP URL.

    Bypasses browser CORS and RTSP limitations while routing every frame through
    the unified detection engine and broadcasting ALERT/ADVISORY events over WS.
    """
    check = validate_and_classify_url(url)
    if not check.allowed or check.classification == "supported_platform_integration":
        raise HTTPException(
            status_code=400,
            detail=f"{check.classification}: {check.reason}. {check.hint}".strip(),
        )
    try:
        import cv2
    except ImportError as exc:
        raise HTTPException(status_code=501, detail=f"OpenCV unavailable: {exc}")

    cap = cv2.VideoCapture(url.strip())
    if not cap.isOpened():
        cap.release()
        raise HTTPException(
            status_code=502,
            detail="Could not open video URL stream server-side. Check reachability, CORS/auth, or upload the file locally.",
        )

    cid = f"url-stream-{uuid.uuid4().hex[:6]}"
    pose, kin, fusion = _try_get_pose_pipeline(cid)

    def _gen():
        sent = 0
        try:
            while sent < max(1, min(max_frames, 3600)):
                ok, frame = cap.read()
                if not ok:
                    break
                result = default_live_engine.process_frame(
                    frame,
                    camera_id=cid,
                    source_type="video_url",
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
                    f"URL [{mode_tag}] | {tier} | S={score:.2f}",
                    (16, 36),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    color,
                    2,
                )
                if tier in ("ALERT", "ADVISORY"):
                    dispatch_detection_event(
                        camera_id=cid,
                        tier=tier,
                        source_type="video_url",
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
                ok_jpg, buf = cv2.imencode(".jpg", frame)
                if not ok_jpg:
                    continue
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
                )
                sent += 1
        finally:
            cap.release()
            default_live_engine.reset_source(cid)

    return StreamingResponse(
        _gen(), media_type="multipart/x-mixed-replace; boundary=frame"
    )
