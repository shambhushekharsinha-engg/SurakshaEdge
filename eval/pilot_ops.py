"""
SurakshaEdge — Phase 0.3 Pilot Collection, Media Inspection & Annotation Operations
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from surakshaedge.eval.manifest import ManifestRecord, compute_sha256
from surakshaedge.eval.metrics import SUPPORTED_TIERS

PILOT_CATEGORY_TARGETS: Dict[str, int] = {
    "falls_collapse": 18,
    "staged_distress": 12,
    "sports_exercise": 12,
    "dancing_celebrations": 10,
    "crowd_shouting": 12,
    "normal_walking": 16,
    "environmental_challenges": 20,
}


def inspect_media_file(media_path: Path) -> Dict[str, Any]:
    """Inspect local video/audio file for checksum, streams, duration, and corruption."""
    if not media_path.exists():
        return {
            "exists": False,
            "corrupt": False,
            "checksum_sha256": "",
            "duration_seconds": 0.0,
            "video_available": False,
            "audio_available": False,
        }

    sha = compute_sha256(media_path)
    suffix = media_path.suffix.lower()
    video_ok = False
    audio_ok = False
    duration_s = 0.0
    corrupt = False

    if suffix in (".wav", ".flac", ".ogg"):
        try:
            import soundfile as sf
            info = sf.info(str(media_path))
            audio_ok = info.frames > 0 and info.samplerate > 0
            duration_s = float(info.duration)
        except Exception:
            corrupt = True
    else:
        try:
            import cv2
            cap = cv2.VideoCapture(str(media_path))
            if cap.isOpened():
                frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
                ret, _ = cap.read()
                video_ok = bool(ret and frames > 0)
                duration_s = float(frames / fps) if fps > 0 else 0.0
                if not video_ok:
                    corrupt = True
            else:
                corrupt = True
            cap.release()
        except Exception:
            corrupt = True

        wav_sidecar = media_path.with_suffix(".wav")
        if wav_sidecar.exists():
            try:
                import soundfile as sf
                info = sf.info(str(wav_sidecar))
                audio_ok = info.frames > 0 and info.samplerate > 0
            except Exception:
                pass

    return {
        "exists": True,
        "corrupt": corrupt,
        "checksum_sha256": sha,
        "duration_seconds": round(duration_s, 3),
        "video_available": video_ok,
        "audio_available": audio_ok,
    }


def quarantine_record(rec: ManifestRecord, reason: str) -> ManifestRecord:
    """Explicitly mark a record QUARANTINED (never auto-approves)."""
    rec.review_status = "QUARANTINED"
    rec.notes = f"{rec.notes} | QUARANTINED: {reason}".strip(" |")
    return rec


def build_pilot_inventory(
    records: Sequence[ManifestRecord],
    category_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Summarize pilot counts, modality coverage, and category shortages."""
    category_map = category_map or {}
    counts = {"APPROVED": 0, "QUARANTINED": 0, "REJECTED": 0, "PENDING_REVIEW": 0, "EXPIRED": 0}
    modality = {"both": 0, "video_only": 0, "audio_only": 0, "neither": 0}
    cat_counts = {k: 0 for k in PILOT_CATEGORY_TARGETS}

    for r in records:
        counts[r.review_status] = counts.get(r.review_status, 0) + 1
        if r.review_status == "APPROVED":
            if r.video_available and r.audio_available:
                modality["both"] += 1
            elif r.video_available:
                modality["video_only"] += 1
            elif r.audio_available:
                modality["audio_only"] += 1
            else:
                modality["neither"] += 1
            cat = category_map.get(r.clip_id, "")
            if cat in cat_counts:
                cat_counts[cat] += 1

    composition = {
        k: {"target": tgt, "approved": cat_counts[k], "shortage": max(0, tgt - cat_counts[k])}
        for k, tgt in PILOT_CATEGORY_TARGETS.items()
    }
    return {
        "total_records": len(records),
        "status_counts": counts,
        "modality_coverage": modality,
        "category_composition": composition,
        "total_target": sum(PILOT_CATEGORY_TARGETS.values()),
        "total_approved": counts["APPROVED"],
    }


@dataclass
class AnnotationRecord:
    clip_id: str
    annotator_id: str
    visual_evidence: bool
    audio_evidence: bool
    expected_tier: str
    event_start: float = 0.0
    event_end: float = 0.0
    confidence: float = 1.0
    uncertainty_reason: str = ""

    def is_valid(self) -> bool:
        if self.expected_tier not in SUPPORTED_TIERS:
            return False
        if self.event_start < 0 or self.event_end < self.event_start:
            return False
        if self.expected_tier == "UNCERTAIN" and not self.uncertainty_reason:
            return False
        return True


def check_annotator_agreement(a: AnnotationRecord, b: AnnotationRecord) -> Dict[str, Any]:
    """Compare two independent annotations for the same clip."""
    tier_match = a.expected_tier == b.expected_tier
    vis_match = a.visual_evidence == b.visual_evidence
    aud_match = a.audio_evidence == b.audio_evidence
    return {
        "clip_id": a.clip_id,
        "agreed": tier_match and vis_match and aud_match,
        "tier_match": tier_match,
        "disagreements": [
            k for k, ok in [("tier", tier_match), ("visual", vis_match), ("audio", aud_match)] if not ok
        ],
    }
