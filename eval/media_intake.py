"""Phase 0.8: Secure Local Media Intake & Multimodal Coverage Assessment.

Reuses:
- eval/pilot_ops.py:inspect_media_file
- eval/manifest.py:compute_sha256
- eval/acquisition.py:AcquisitionRecord, check_eligibility
- eval/phase07_evaluation.py:run_phase07_pipeline
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from eval.acquisition import AcquisitionRecord, PermissionRecord
from eval.annotation_workflow import ClipAnnotationBundle
from eval.dataset_quality import analyze_dataset_quality, detect_duplicates
from eval.manifest import compute_sha256
from eval.phase07_evaluation import run_phase07_pipeline
from eval.pilot_ops import inspect_media_file

SUPPORTED_EXTENSIONS = (".mp4", ".avi", ".mov", ".mkv", ".wav", ".flac", ".mp3")


@dataclass
class MediaIntakeResult:
    """Sanitized result of local media intake (no absolute personal paths)."""

    clip_id: str
    filename: str
    sha256: str
    supported_format: bool
    corrupted: bool
    video_available: bool
    audio_available: bool
    duration_seconds: Optional[float]
    status: str  # Always PENDING_REVIEW on intake
    error: str = ""


def intake_local_media(
    media_path: Path,
    clip_id: str,
    source_id: str,
    source_type: str,
    category: str,
    acquisition_date: str,
) -> Tuple[AcquisitionRecord, MediaIntakeResult]:
    """Inspect a local media file and create a PENDING_REVIEW AcquisitionRecord.

    Never auto-approves media.
    """
    ext = media_path.suffix.lower()
    supported = ext in SUPPORTED_EXTENSIONS

    if not media_path.exists():
        intake = MediaIntakeResult(
            clip_id=clip_id,
            filename=media_path.name,
            sha256="",
            supported_format=supported,
            corrupted=True,
            video_available=False,
            audio_available=False,
            duration_seconds=None,
            status="PENDING_REVIEW",
            error="file_not_found",
        )
        rec = AcquisitionRecord(
            clip_id=clip_id,
            source_id=source_id,
            source_type=source_type,
            category=category,
            acquisition_date=acquisition_date,
            status="PENDING_REVIEW",
            video_available=False,
            audio_available=False,
            permission=PermissionRecord(),
        )
        return rec, intake

    sha = compute_sha256(media_path)
    info = inspect_media_file(media_path)
    corrupted = bool(info.get("corrupt", False)) or not supported
    vid = bool(info.get("video_available", False))
    aud = bool(info.get("audio_available", False))
    dur = info.get("duration_seconds")

    intake = MediaIntakeResult(
        clip_id=clip_id,
        filename=media_path.name,
        sha256=sha,
        supported_format=supported,
        corrupted=corrupted,
        video_available=vid,
        audio_available=aud,
        duration_seconds=dur,
        status="PENDING_REVIEW",
        error="" if not corrupted else ("unsupported_format" if not supported else "corrupted_media"),
    )
    rec = AcquisitionRecord(
        clip_id=clip_id,
        source_id=source_id,
        source_type=source_type,
        category=category,
        acquisition_date=acquisition_date,
        status="PENDING_REVIEW",
        video_available=vid,
        audio_available=aud,
        permission=PermissionRecord(),
    )
    return rec, intake


def assess_modality_coverage(records: List[AcquisitionRecord]) -> Dict[str, Any]:
    """Classify modality coverage and per-mode evaluation suitability."""
    both: List[str] = []
    video_only: List[str] = []
    audio_only: List[str] = []
    neither: List[str] = []

    for r in records:
        if r.video_available and r.audio_available:
            both.append(r.clip_id)
        elif r.video_available:
            video_only.append(r.clip_id)
        elif r.audio_available:
            audio_only.append(r.clip_id)
        else:
            neither.append(r.clip_id)

    vision_suitable = both + video_only
    audio_suitable = both + audio_only
    fusion_suitable = both
    multimodal_suitable = both

    return {
        "total_records": len(records),
        "counts": {
            "both": len(both),
            "video_only": len(video_only),
            "audio_only": len(audio_only),
            "neither": len(neither),
        },
        "mode_suitability": {
            "vision_only": {"eligible_count": len(vision_suitable), "supported": len(vision_suitable) > 0},
            "audio_only": {"eligible_count": len(audio_suitable), "supported": len(audio_suitable) > 0},
            "fusion": {"eligible_count": len(fusion_suitable), "supported": len(fusion_suitable) > 0},
            "multimodal": {"eligible_count": len(multimodal_suitable), "supported": len(multimodal_suitable) > 0},
        },
    }


def run_phase08_pipeline(
    records: List[AcquisitionRecord],
    freeze_record: Optional[Dict[str, Any]] = None,
    annotation_bundles: Optional[List[ClipAnnotationBundle]] = None,
    duplicate_entries: Optional[List[Dict[str, Any]]] = None,
    manifest_path: Optional[Path] = None,
    model_available: bool = True,
    audio_cnn_available: bool = False,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Run Phase 0.8 acquisition, quality, modality, and baseline evaluation orchestration."""
    modality = assess_modality_coverage(records)
    quality = analyze_dataset_quality(records, annotation_bundles=annotation_bundles)
    dups = detect_duplicates(duplicate_entries or [])
    p7 = run_phase07_pipeline(
        records=records,
        freeze_record=freeze_record,
        annotation_bundles=annotation_bundles,
        manifest_path=manifest_path,
        model_available=model_available,
        audio_cnn_available=audio_cnn_available,
        now=now,
    )

    if p7["path"] == "PATH_B":
        final_status = "PHASE08_SOFTWARE_PASS_DATA_BLOCKED"
    else:
        final_status = "PHASE08_REAL_WORLD_BASELINE_COMPLETED"

    return {
        "final_status": final_status,
        "modality_coverage": modality,
        "quality_summary": quality,
        "duplicate_summary": {
            "exact_checksum_duplicates": len(dups.exact_checksum_duplicates),
            "duplicate_clip_ids": len(dups.duplicate_clip_ids),
            "near_duplicate_candidates": len(dups.near_duplicate_candidates),
        },
        "evaluation": p7,
    }
