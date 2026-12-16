"""Phase 0.5 Dataset Acquisition Operations, Consent Governance & Freeze Protocol.

Provides:
- AcquisitionRecord & AcquisitionBatch with explicit state transitions
- Separate permission & consent governance fields and reusable eligibility checker
- Seven-category pilot tracker (100-clip target, 75-clip minimum usable threshold)
- Dataset freeze operation with deterministic source-grouped 70/15/15 splitting
"""

from __future__ import annotations

import hashlib
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from eval.manifest import ManifestRecord, compute_sha256
from eval.pilot_ops import PILOT_CATEGORY_TARGETS
from eval.split_dataset import assign_splits

MIN_PILOT_CLIPS = 75
VALIDATOR_VERSION = "0.5.0"

ACQUISITION_STATUSES = (
    "PENDING_REVIEW",
    "APPROVED",
    "QUARANTINED",
    "REJECTED",
    "EXPIRED",
)

SOURCE_TYPES = (
    "creator_authorized",
    "consented_staged_adult",
    "research_dataset_verified",
    "institution_authorized",
    "other_explicitly_approved",
)

ALLOWED_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "PENDING_REVIEW": ("APPROVED", "QUARANTINED", "REJECTED", "EXPIRED"),
    "QUARANTINED": ("PENDING_REVIEW", "APPROVED", "REJECTED", "EXPIRED"),
    "APPROVED": ("QUARANTINED", "EXPIRED", "REJECTED"),
    "EXPIRED": ("PENDING_REVIEW", "QUARANTINED", "REJECTED"),
    "REJECTED": ("PENDING_REVIEW",),
}


@dataclass
class PermissionRecord:
    """Structured permission and consent governance record."""

    source_ownership_verified: bool = False
    access_permission: bool = False
    ml_development_permission: bool = False
    retention_permission: bool = False
    annotation_eval_permission: bool = False
    redistribution_permission: bool = False
    participant_consent_required: bool = False
    participant_consent_obtained: bool = False
    consent_covers_research: bool = False
    consent_revoked: bool = False
    permission_revoked: bool = False
    retention_deadline: str = ""  # ISO-8601 date or timestamp, empty if none
    geographic_restrictions: str = ""
    licence_id: str = ""
    licence_version: str = ""
    evidence_ref: str = ""  # Non-PII internal reference ID
    reviewer_id: str = ""
    reviewed_at: str = ""


@dataclass
class EligibilityResult:
    """Structured result from the reusable permission/consent eligibility checker."""

    eligible: bool
    reasons: List[str] = field(default_factory=list)


@dataclass
class AcquisitionRecord:
    """Tracks a single candidate or approved media clip through acquisition."""

    clip_id: str
    source_id: str
    source_type: str
    category: str
    acquisition_date: str
    status: str = "PENDING_REVIEW"
    video_available: bool = False
    audio_available: bool = False
    annotation_complete: bool = False
    permission: PermissionRecord = field(default_factory=PermissionRecord)
    notes: str = ""
    audit_history: List[Dict[str, str]] = field(default_factory=list)

    def transition_to(
        self,
        new_status: str,
        reviewer_id: str,
        reason: str = "",
        now: Optional[datetime] = None,
    ) -> None:
        """Explicitly transition status with validation and audit logging."""
        if new_status not in ACQUISITION_STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        if new_status == self.status:
            return
        allowed = ALLOWED_TRANSITIONS.get(self.status, ())
        if new_status not in allowed:
            raise ValueError(
                f"Transition {self.status} -> {new_status} is not permitted"
            )
        if new_status == "APPROVED":
            elig = check_eligibility(self, now=now, require_approved_status=False)
            if not elig.eligible:
                raise ValueError(
                    "Cannot approve record; eligibility checks failed: "
                    + "; ".join(elig.reasons)
                )
        ts = (now or datetime.now(timezone.utc)).isoformat()
        self.audit_history.append(
            {
                "from_status": self.status,
                "to_status": new_status,
                "reviewer_id": reviewer_id,
                "reason": reason,
                "timestamp": ts,
            }
        )
        self.status = new_status


@dataclass
class AcquisitionBatch:
    """A collection of AcquisitionRecords."""

    batch_id: str
    created_at: str
    records: List[AcquisitionRecord] = field(default_factory=list)

    def add_record(self, record: AcquisitionRecord) -> None:
        if any(r.clip_id == record.clip_id for r in self.records):
            raise ValueError(f"Duplicate clip_id in batch: {record.clip_id}")
        self.records.append(record)


def check_eligibility(
    record: AcquisitionRecord,
    now: Optional[datetime] = None,
    require_approved_status: bool = True,
) -> EligibilityResult:
    """Reusable eligibility checker integrating permission, consent, and status."""
    reasons: List[str] = []
    perm = record.permission
    current_time = now or datetime.now(timezone.utc)

    if require_approved_status and record.status != "APPROVED":
        reasons.append(f"status_not_approved:{record.status}")

    if record.status == "QUARANTINED":
        reasons.append("record_quarantined")
    elif record.status == "EXPIRED":
        reasons.append("record_expired")
    elif record.status == "REJECTED":
        reasons.append("record_rejected")

    if record.source_type not in SOURCE_TYPES:
        reasons.append(f"invalid_source_type:{record.source_type}")

    if not perm.source_ownership_verified:
        reasons.append("missing_source_ownership_verification")
    if not perm.access_permission:
        reasons.append("missing_access_permission")
    if not perm.ml_development_permission:
        reasons.append("missing_ml_development_permission")
    if not perm.retention_permission:
        reasons.append("missing_retention_permission")
    if not perm.annotation_eval_permission:
        reasons.append("missing_annotation_eval_permission")
    if not perm.licence_id:
        reasons.append("missing_licence_id")
    if not perm.evidence_ref:
        reasons.append("missing_permission_evidence_ref")
    if not perm.reviewer_id:
        reasons.append("missing_reviewer_id")

    if perm.consent_revoked:
        reasons.append("consent_revoked")
    if perm.permission_revoked:
        reasons.append("permission_revoked")

    if perm.participant_consent_required:
        if not perm.participant_consent_obtained:
            reasons.append("missing_participant_consent")
        if not perm.consent_covers_research:
            reasons.append("consent_does_not_cover_research")

    if perm.retention_deadline:
        try:
            deadline = datetime.fromisoformat(
                perm.retention_deadline.replace("Z", "+00:00")
            )
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)
            if current_time > deadline:
                reasons.append("retention_deadline_expired")
        except ValueError:
            reasons.append("invalid_retention_deadline_format")

    return EligibilityResult(eligible=(len(reasons) == 0), reasons=reasons)


def build_seven_category_report(
    records: List[AcquisitionRecord],
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Compute honest 7-category pilot progress without fabricating clips."""
    by_cat: Dict[str, Dict[str, int]] = {}
    for cat, target in PILOT_CATEGORY_TARGETS.items():
        by_cat[cat] = {
            "target": target,
            "acquired": 0,
            "approved": 0,
            "quarantined": 0,
            "rejected": 0,
            "pending_review": 0,
            "expired": 0,
            "shortage": target,
            "video_only": 0,
            "audio_only": 0,
            "both_modalities": 0,
            "neither_modality": 0,
            "permission_complete": 0,
            "consent_complete": 0,
            "annotation_complete": 0,
        }

    for rec in records:
        if rec.category not in by_cat:
            continue
        c = by_cat[rec.category]
        c["acquired"] += 1
        status_key = rec.status.lower()
        if status_key in c:
            c[status_key] += 1

        if rec.video_available and rec.audio_available:
            c["both_modalities"] += 1
        elif rec.video_available:
            c["video_only"] += 1
        elif rec.audio_available:
            c["audio_only"] += 1
        else:
            c["neither_modality"] += 1

        elig = check_eligibility(rec, now=now, require_approved_status=False)
        if elig.eligible:
            c["permission_complete"] += 1
        if (
            not rec.permission.participant_consent_required
            or (
                rec.permission.participant_consent_obtained
                and rec.permission.consent_covers_research
                and not rec.permission.consent_revoked
            )
        ):
            c["consent_complete"] += 1
        if rec.annotation_complete:
            c["annotation_complete"] += 1

    for cat, c in by_cat.items():
        c["shortage"] = max(0, c["target"] - c["approved"])

    total_approved = sum(c["approved"] for c in by_cat.values())
    total_target = sum(PILOT_CATEGORY_TARGETS.values())
    return {
        "total_target": total_target,
        "min_usable_threshold": MIN_PILOT_CLIPS,
        "total_acquired": sum(c["acquired"] for c in by_cat.values()),
        "total_approved": total_approved,
        "total_shortage": max(0, total_target - total_approved),
        "meets_min_threshold": total_approved >= MIN_PILOT_CLIPS,
        "categories": by_cat,
    }


def _get_git_commit_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except Exception:
        return "unknown"


def freeze_dataset(
    records: List[AcquisitionRecord],
    manifest_records: Optional[List[ManifestRecord]] = None,
    manifest_path: Optional[Path] = None,
    dataset_version: str = "pilot-v0.5",
    annotation_version: str = "ann-v0.5",
    seed: int = 42,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Freeze an approved dataset with deterministic 70/15/15 source-grouped splits.

    Blocks if fewer than MIN_PILOT_CLIPS (75) approved eligible clips exist.
    """
    eligible_records = [
        r for r in records if check_eligibility(r, now=now).eligible
    ]
    ts = (now or datetime.now(timezone.utc)).isoformat()

    if manifest_path and manifest_path.exists():
        manifest_sha = compute_sha256(manifest_path)
    else:
        payload = "|".join(sorted(r.clip_id for r in eligible_records)).encode("utf-8")
        manifest_sha = hashlib.sha256(payload).hexdigest()

    if len(eligible_records) < MIN_PILOT_CLIPS:
        return {
            "status": "BLOCKED",
            "reason": (
                f"Insufficient approved eligible clips ({len(eligible_records)} "
                f"< {MIN_PILOT_CLIPS} minimum threshold)."
            ),
            "dataset_version": dataset_version,
            "freeze_timestamp": ts,
            "manifest_sha256": manifest_sha,
            "approved_eligible_count": len(eligible_records),
            "min_required": MIN_PILOT_CLIPS,
            "validator_version": VALIDATOR_VERSION,
            "code_commit_sha": _get_git_commit_sha(),
        }

    # Build ManifestRecord stubs for assign_splits if not provided
    if manifest_records is None:
        m_recs = [
            ManifestRecord(
                clip_id=r.clip_id,
                source_id=r.source_id,
                source_type=r.source_type,
                source_url="",
                creator="",
                title="",
                access_date=r.acquisition_date,
                licence_name=r.permission.licence_id,
                licence_version=r.permission.licence_version,
                licence_url="",
                permission_evidence=r.permission.evidence_ref,
                consent_status="OBTAINED" if r.permission.participant_consent_obtained else "NOT_REQUIRED",
                permitted_purposes="ml_eval",
                attribution="",
                modification_allowed="false",
                commercial_use_status="non_commercial",
                privacy_review_status="APPROVED",
                review_status="APPROVED",
                local_media_path="",
                checksum_sha256="",
                duration_seconds=0.0,
                video_available=r.video_available,
                audio_available=r.audio_available,
            )
            for r in eligible_records
        ]
    else:
        eligible_ids = {r.clip_id for r in eligible_records}
        m_recs = [m for m in manifest_records if m.clip_id in eligible_ids]

    split_result = assign_splits(
        m_recs,
        train_ratio=0.70,
        val_ratio=0.15,
        test_ratio=0.15,
        seed=seed,
        dataset_version=dataset_version,
    )

    cat_dist: Dict[str, int] = {}
    mod_dist = {"video_only": 0, "audio_only": 0, "both": 0, "neither": 0}
    for r in eligible_records:
        cat_dist[r.category] = cat_dist.get(r.category, 0) + 1
        if r.video_available and r.audio_available:
            mod_dist["both"] += 1
        elif r.video_available:
            mod_dist["video_only"] += 1
        elif r.audio_available:
            mod_dist["audio_only"] += 1
        else:
            mod_dist["neither"] += 1

    return {
        "status": "FROZEN",
        "dataset_version": dataset_version,
        "freeze_timestamp": ts,
        "manifest_sha256": manifest_sha,
        "approved_clip_ids": [r.clip_id for r in eligible_records],
        "approved_eligible_count": len(eligible_records),
        "annotation_version": annotation_version,
        "permission_eligibility_status": "ALL_ELIGIBLE",
        "source_grouping_strategy": "deterministic_source_id_hash",
        "split_seed": seed,
        "splits": split_result["splits"],
        "split_counts": split_result["counts"],
        "test_split_locked": True,
        "category_distribution": cat_dist,
        "modality_distribution": mod_dist,
        "validator_version": VALIDATOR_VERSION,
        "code_commit_sha": _get_git_commit_sha(),
    }


def sanitize_record_for_report(record: AcquisitionRecord) -> Dict[str, Any]:
    """Return a sanitized dict with no PII or private evidence paths."""
    d = asdict(record)
    d["permission"].pop("evidence_ref", None)
    d.pop("notes", None)
    return d
