"""
SurakshaEdge — Dataset Manifest Schema & Helpers (Phase 0.2)
"""
from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

REVIEW_STATUSES = ("PENDING_REVIEW", "APPROVED", "QUARANTINED", "REJECTED", "EXPIRED")


@dataclass
class ManifestRecord:
    clip_id: str
    source_id: str = ""
    source_type: str = ""
    source_url: str = ""
    creator: str = ""
    title: str = ""
    access_date: str = ""
    licence_name: str = ""
    licence_version: str = ""
    licence_url: str = ""
    permission_evidence: str = ""
    consent_status: str = ""
    permitted_purposes: str = ""
    attribution: str = ""
    modification_allowed: str = "false"
    commercial_use_status: str = "UNKNOWN"
    privacy_review_status: str = "PENDING"
    review_status: str = "PENDING_REVIEW"
    local_media_path: str = ""
    checksum_sha256: str = ""
    duration_seconds: float = 0.0
    video_available: bool = False
    audio_available: bool = False
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(csv_path: str) -> List[ManifestRecord]:
    records: List[ManifestRecord] = []
    p = Path(csv_path)
    if not p.exists():
        return records
    with open(p, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records.append(ManifestRecord(
                clip_id=(row.get("clip_id") or "").strip(),
                source_id=(row.get("source_id") or "").strip(),
                source_type=(row.get("source_type") or "").strip(),
                source_url=(row.get("source_url") or "").strip(),
                creator=(row.get("creator") or "").strip(),
                title=(row.get("title") or "").strip(),
                access_date=(row.get("access_date") or "").strip(),
                licence_name=(row.get("licence_name") or "").strip(),
                licence_version=(row.get("licence_version") or "").strip(),
                licence_url=(row.get("licence_url") or "").strip(),
                permission_evidence=(row.get("permission_evidence") or "").strip(),
                consent_status=(row.get("consent_status") or "").strip(),
                permitted_purposes=(row.get("permitted_purposes") or "").strip(),
                attribution=(row.get("attribution") or "").strip(),
                modification_allowed=(row.get("modification_allowed") or "false").strip(),
                commercial_use_status=(row.get("commercial_use_status") or "UNKNOWN").strip(),
                privacy_review_status=(row.get("privacy_review_status") or "PENDING").strip(),
                review_status=(row.get("review_status") or "PENDING_REVIEW").strip(),
                local_media_path=(row.get("local_media_path") or "").strip(),
                checksum_sha256=(row.get("checksum_sha256") or "").strip(),
                duration_seconds=float(row.get("duration_seconds") or 0.0),
                video_available=str(row.get("video_available", "")).lower() in ("true", "1", "yes"),
                audio_available=str(row.get("audio_available", "")).lower() in ("true", "1", "yes"),
                notes=(row.get("notes") or "").strip(),
            ))
    return records


def filter_approved(records: List[ManifestRecord]) -> List[ManifestRecord]:
    """Return only APPROVED records with non-empty licence/permission evidence."""
    return [
        r for r in records
        if r.review_status == "APPROVED" and r.licence_name and r.permission_evidence
    ]


def example_placeholder_manifest() -> List[Dict[str, Any]]:
    """Synthetic placeholder records for schema documentation (NOT real approved clips)."""
    return [
        ManifestRecord(
            clip_id="SYNTH_PLACEHOLDER_01",
            source_id="SYNTH_SRC_01",
            source_type="synthetic_placeholder",
            licence_name="SYNTHETIC_EXAMPLE_ONLY",
            permission_evidence="NOT_REAL_MEDIA",
            consent_status="NOT_APPLICABLE",
            review_status="QUARANTINED",
            notes="Synthetic schema example only — never use in training or evaluation.",
        ).to_dict()
    ]
