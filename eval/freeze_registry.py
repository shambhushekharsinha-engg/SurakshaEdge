"""Phase 0.6A, 0.6E & 0.6F: Permission Revocation, Freeze Integrity & Evaluation Input Validation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from eval.acquisition import AcquisitionRecord, check_eligibility
from eval.manifest import compute_sha256


@dataclass
class FreezeValidationResult:
    """Structured result of freeze integrity validation."""

    valid: bool
    status: str  # VALID | INVALIDATED | TAMPERED | BLOCKED_INSUFFICIENT_APPROVED_DATA | ERROR
    blocking_reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class EvaluationInputValidation:
    """Structured result of pre-evaluation input validation (Phase 0.6F)."""

    valid: bool
    status: str  # READY | MODEL_UNAVAILABLE | MISSING_MEDIA | INVALID_FREEZE | BLOCKED
    blocking_reasons: List[str] = field(default_factory=list)


class FreezeRegistry:
    """Immutable registry of frozen dataset versions."""

    def __init__(self) -> None:
        self._versions: Dict[str, Dict[str, Any]] = {}

    def register_freeze(self, freeze_record: Dict[str, Any]) -> None:
        version = freeze_record.get("dataset_version")
        if not version:
            raise ValueError("freeze_record must include dataset_version")
        if version in self._versions:
            raise ValueError(
                f"Frozen dataset version '{version}' already exists and cannot be overwritten"
            )
        if freeze_record.get("status") == "FROZEN":
            freeze_record.setdefault("invalidated", False)
            freeze_record.setdefault("requires_review", False)
            freeze_record.setdefault("invalidation_reasons", [])
        self._versions[version] = freeze_record

    def get(self, dataset_version: str) -> Optional[Dict[str, Any]]:
        return self._versions.get(dataset_version)

    def list_versions(self) -> List[str]:
        return list(self._versions.keys())

    def find_versions_referencing(self, clip_id: str) -> List[str]:
        affected: List[str] = []
        for ver, rec in self._versions.items():
            if clip_id in rec.get("approved_clip_ids", []):
                affected.append(ver)
        return affected

    def flag_affected_versions(
        self, clip_id: str, reason: str, new_status: str = "INVALIDATED"
    ) -> List[str]:
        affected = self.find_versions_referencing(clip_id)
        for ver in affected:
            rec = self._versions[ver]
            rec["invalidated"] = True
            rec["requires_review"] = True
            rec["status"] = new_status
            reasons = rec.setdefault("invalidation_reasons", [])
            entry = f"{clip_id}:{reason}"
            if entry not in reasons:
                reasons.append(entry)
        return affected


def revoke_permission(
    record: AcquisitionRecord,
    reviewer_id: str,
    reason: str,
    registry: Optional[FreezeRegistry] = None,
    now: Optional[datetime] = None,
) -> List[str]:
    """Revoke permission on a record, preserve audit history, and flag affected freezes."""
    record.permission.permission_revoked = True
    if record.status != "QUARANTINED":
        record.transition_to("QUARANTINED", reviewer_id=reviewer_id, reason=reason, now=now)
    else:
        ts = (now or datetime.now(timezone.utc)).isoformat()
        record.audit_history.append(
            {
                "from_status": record.status,
                "to_status": "QUARANTINED",
                "reviewer_id": reviewer_id,
                "reason": f"permission_revoked:{reason}",
                "timestamp": ts,
            }
        )
    if registry is not None:
        return registry.flag_affected_versions(
            record.clip_id, f"permission_revoked:{reason}", new_status="INVALIDATED_PERMISSION_REVOKED"
        )
    return []


def withdraw_consent(
    record: AcquisitionRecord,
    reviewer_id: str,
    reason: str,
    registry: Optional[FreezeRegistry] = None,
    now: Optional[datetime] = None,
) -> List[str]:
    """Record participant consent withdrawal and flag affected frozen datasets."""
    record.permission.consent_revoked = True
    if record.status != "QUARANTINED":
        record.transition_to("QUARANTINED", reviewer_id=reviewer_id, reason=reason, now=now)
    else:
        ts = (now or datetime.now(timezone.utc)).isoformat()
        record.audit_history.append(
            {
                "from_status": record.status,
                "to_status": "QUARANTINED",
                "reviewer_id": reviewer_id,
                "reason": f"consent_withdrawn:{reason}",
                "timestamp": ts,
            }
        )
    if registry is not None:
        return registry.flag_affected_versions(
            record.clip_id, f"consent_withdrawn:{reason}", new_status="INVALIDATED_CONSENT_WITHDRAWN"
        )
    return []


def validate_freeze_integrity(
    freeze_record: Dict[str, Any],
    current_records: List[AcquisitionRecord],
    manifest_path: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> FreezeValidationResult:
    """Verify freeze integrity: checksum, current eligibility, source-group leakage, and test lock."""
    reasons: List[str] = []
    warnings: List[str] = []

    if freeze_record.get("status") == "BLOCKED":
        return FreezeValidationResult(
            valid=False,
            status="BLOCKED_INSUFFICIENT_APPROVED_DATA",
            blocking_reasons=[freeze_record.get("reason", "freeze_blocked")],
        )

    if freeze_record.get("invalidated"):
        reasons.extend(freeze_record.get("invalidation_reasons", ["freeze_invalidated"]))

    # Recalculate manifest checksum
    clip_ids = freeze_record.get("approved_clip_ids", [])
    if manifest_path is not None and manifest_path.exists():
        actual_sha = compute_sha256(manifest_path)
    else:
        payload = "|".join(sorted(clip_ids)).encode("utf-8")
        actual_sha = hashlib.sha256(payload).hexdigest()

    if actual_sha != freeze_record.get("manifest_sha256"):
        reasons.append("manifest_checksum_mismatch_tampering_detected")

    # Recheck every clip's current eligibility
    rec_map = {r.clip_id: r for r in current_records}
    for cid in clip_ids:
        if cid not in rec_map:
            reasons.append(f"missing_clip_record:{cid}")
            continue
        elig = check_eligibility(rec_map[cid], now=now)
        if not elig.eligible:
            reasons.append(f"ineligible_clip:{cid}:{'|'.join(elig.reasons)}")

    # Check source-group leakage across splits
    splits = freeze_record.get("splits", {})
    source_to_splits: Dict[str, set] = {}
    for split_name, split_cids in splits.items():
        for cid in split_cids:
            if cid in rec_map:
                sid = rec_map[cid].source_id
                source_to_splits.setdefault(sid, set()).add(split_name)
    for sid, s_set in source_to_splits.items():
        if len(s_set) > 1:
            reasons.append(f"source_group_leakage:{sid}:{'+'.join(sorted(s_set))}")

    if not freeze_record.get("test_split_locked", False):
        reasons.append("test_split_not_locked")

    if reasons:
        status = "TAMPERED" if "manifest_checksum_mismatch_tampering_detected" in reasons else "INVALIDATED"
        return FreezeValidationResult(
            valid=False, status=status, blocking_reasons=reasons, warnings=warnings
        )

    return FreezeValidationResult(valid=True, status="VALID", blocking_reasons=[], warnings=warnings)


def validate_evaluation_inputs(
    freeze_record: Dict[str, Any],
    current_records: List[AcquisitionRecord],
    split_name: str = "validation",
    manifest_path: Optional[Path] = None,
    model_available: bool = True,
    required_modalities: Tuple[str, ...] = ("video", "audio"),
    now: Optional[datetime] = None,
) -> EvaluationInputValidation:
    """Phase 0.6F: Fail-closed pre-evaluation input validation."""
    if not model_available:
        return EvaluationInputValidation(
            valid=False,
            status="MODEL_UNAVAILABLE",
            blocking_reasons=["model_weights_unavailable"],
        )

    freeze_res = validate_freeze_integrity(
        freeze_record, current_records, manifest_path=manifest_path, now=now
    )
    if not freeze_res.valid:
        return EvaluationInputValidation(
            valid=False,
            status="INVALID_FREEZE",
            blocking_reasons=freeze_res.blocking_reasons,
        )

    splits = freeze_record.get("splits", {})
    if split_name not in splits or not splits[split_name]:
        return EvaluationInputValidation(
            valid=False,
            status="BLOCKED",
            blocking_reasons=[f"invalid_or_empty_split:{split_name}"],
        )

    rec_map = {r.clip_id: r for r in current_records}
    missing_media: List[str] = []
    for cid in splits[split_name]:
        rec = rec_map.get(cid)
        if rec is None:
            missing_media.append(f"missing_record:{cid}")
            continue
        if "video" in required_modalities and not rec.video_available:
            missing_media.append(f"missing_video:{cid}")
        if "audio" in required_modalities and not rec.audio_available:
            missing_media.append(f"missing_audio:{cid}")

    if missing_media:
        return EvaluationInputValidation(
            valid=False,
            status="MISSING_MEDIA",
            blocking_reasons=missing_media,
        )

    return EvaluationInputValidation(valid=True, status="READY", blocking_reasons=[])
