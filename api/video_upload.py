"""Phase 0.16: Safe local video upload and inspection endpoint.

Uses server-generated temporary filenames, strict extension and size limits,
path-traversal protection, and guaranteed cleanup via TemporaryDirectory.
"""

from __future__ import annotations

import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from api.url_safety import validate_and_classify_url
from edge.pyav_adapter import inspect_media_pyav

router = APIRouter(prefix="/api/video", tags=["video-inspection"])

ALLOWED_EXTENSIONS = (".mp4", ".mov", ".mkv", ".avi", ".webm")
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB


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
