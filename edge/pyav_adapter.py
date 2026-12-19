"""Phase 0.14: Optional PyAV media inspection adapter with OpenCV fallback.

Provides container/codec/stream inspection, duration/resolution reporting,
and corrupt media detection without replacing existing ingestion paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import av  # type: ignore[import-not-found]

    _HAS_PYAV = True
except ImportError:
    av = None
    _HAS_PYAV = False


@dataclass
class MediaInspectionResult:
    """Structured result from PyAV or OpenCV fallback media inspection."""

    path: str
    backend: str  # pyav | opencv_fallback | none
    corrupt: bool
    video_available: bool = False
    audio_available: bool = False
    duration_seconds: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    streams: List[Dict[str, Any]] = field(default_factory=list)
    error: str = ""


def inspect_media_pyav(media_path: Path) -> MediaInspectionResult:
    """Inspect a local media file using PyAV if installed, else OpenCV fallback."""
    if not media_path.exists():
        return MediaInspectionResult(
            path=media_path.name,
            backend="none",
            corrupt=True,
            error="file_not_found",
        )

    if _HAS_PYAV and av is not None:
        try:
            with av.open(str(media_path)) as container:
                streams_info: List[Dict[str, Any]] = []
                vid = False
                aud = False
                width = None
                height = None
                fps = None
                for s in container.streams:
                    info: Dict[str, Any] = {
                        "type": s.type,
                        "codec": getattr(s.codec_context, "name", "unknown"),
                    }
                    if s.type == "video":
                        vid = True
                        width = getattr(s.codec_context, "width", None)
                        height = getattr(s.codec_context, "height", None)
                        rate = getattr(s, "average_rate", None)
                        fps = float(rate) if rate else None
                    elif s.type == "audio":
                        aud = True
                    streams_info.append(info)
                dur = float(container.duration / 1_000_000) if container.duration else None
                return MediaInspectionResult(
                    path=media_path.name,
                    backend="pyav",
                    corrupt=False,
                    video_available=vid,
                    audio_available=aud,
                    duration_seconds=dur,
                    width=width,
                    height=height,
                    fps=fps,
                    streams=streams_info,
                )
        except Exception as exc:
            return MediaInspectionResult(
                path=media_path.name,
                backend="pyav",
                corrupt=True,
                error=str(exc),
            )

    # Fallback to OpenCV for video metadata when PyAV is not installed
    try:
        import cv2

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            return MediaInspectionResult(
                path=media_path.name,
                backend="opencv_fallback",
                corrupt=True,
                error="opencv_cannot_open_media",
            )
        try:
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            frames = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0) or None
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0) or None
            dur = (frames / fps) if (fps > 0 and frames > 0) else None
            return MediaInspectionResult(
                path=media_path.name,
                backend="opencv_fallback",
                corrupt=False,
                video_available=True,
                audio_available=False,
                duration_seconds=round(dur, 3) if dur is not None else None,
                width=width,
                height=height,
                fps=round(fps, 3) if fps > 0 else None,
                streams=[{"type": "video", "codec": "unknown_via_opencv"}],
            )
        finally:
            cap.release()
    except Exception as exc:
        return MediaInspectionResult(
            path=media_path.name,
            backend="opencv_fallback",
            corrupt=True,
            error=str(exc),
        )
