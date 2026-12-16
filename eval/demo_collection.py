"""Phase 0.9: Controlled Data Collection Campaign Support (15-Sample Demo Batch).

Isolates demo/candidate samples from the approved evaluation manifest and
enforces fail-closed provenance validation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from eval.acquisition import AcquisitionRecord, PermissionRecord

DEMO_SAMPLE_STATUSES = (
    "DEMO_ONLY_NOT_VALIDATED",
    "PENDING_REVIEW",
    "APPROVED",
    "QUARANTINED",
    "REJECTED",
)

PHASE09_CAMPAIGN_TARGETS: Dict[str, int] = {
    "falls_collapse": 3,
    "safe_staged_distress": 2,
    "sports_exercise": 2,
    "dancing_celebrations": 1,
    "crowd_shouting_cheering": 2,
    "normal_walking_interaction": 2,
    "environmental_challenges": 3,
}


@dataclass
class DemoSampleRecord:
    """Isolated demo/candidate sample record with full provenance fields."""

    clip_id: str
    source_url: str
    creator: str
    licence: str
    licence_evidence: str
    permission_scope: str
    consent_status: str
    sha256: str
    duration_seconds: Optional[float]
    video_available: bool
    audio_available: bool
    category: str
    review_status: str = "DEMO_ONLY_NOT_VALIDATED"

    def to_acquisition_record(self, source_id: str, acquisition_date: str) -> AcquisitionRecord:
        """Convert to AcquisitionRecord; DEMO_ONLY_NOT_VALIDATED maps to PENDING_REVIEW (never APPROVED)."""
        mapped_status = (
            "PENDING_REVIEW"
            if self.review_status == "DEMO_ONLY_NOT_VALIDATED"
            else self.review_status
        )
        return AcquisitionRecord(
            clip_id=self.clip_id,
            source_id=source_id,
            source_type="creator_authorized",
            category=self.category,
            acquisition_date=acquisition_date,
            status=mapped_status,
            video_available=self.video_available,
            audio_available=self.audio_available,
            permission=PermissionRecord(
                licence_id=self.licence,
                evidence_ref=self.licence_evidence,
            ),
        )


@dataclass
class ProvenanceValidationResult:
    """Fail-closed provenance validation result."""

    valid: bool
    reasons: List[str] = field(default_factory=list)


def validate_demo_provenance(record: DemoSampleRecord) -> ProvenanceValidationResult:
    """Fail closed on missing or invalid provenance fields."""
    reasons: List[str] = []
    if not record.clip_id.strip():
        reasons.append("missing_clip_id")
    if not record.source_url.strip():
        reasons.append("missing_source_url")
    if not record.creator.strip():
        reasons.append("missing_creator")
    if not record.licence.strip():
        reasons.append("missing_licence")
    if not record.licence_evidence.strip():
        reasons.append("missing_licence_evidence")
    if not record.permission_scope.strip():
        reasons.append("missing_permission_scope")
    if not record.consent_status.strip():
        reasons.append("missing_consent_status")
    if record.category not in PHASE09_CAMPAIGN_TARGETS:
        reasons.append(f"invalid_category:{record.category}")
    if record.review_status not in DEMO_SAMPLE_STATUSES:
        reasons.append(f"invalid_review_status:{record.review_status}")
    return ProvenanceValidationResult(valid=(len(reasons) == 0), reasons=reasons)


class DemoManifest:
    """Isolated manifest for demo/candidate samples; never mixes with approved eval manifest."""

    def __init__(self) -> None:
        self.records: List[DemoSampleRecord] = []

    def add(self, record: DemoSampleRecord) -> None:
        prov = validate_demo_provenance(record)
        if not prov.valid:
            raise ValueError("Invalid provenance: " + "; ".join(prov.reasons))
        if any(r.clip_id == record.clip_id for r in self.records):
            raise ValueError(f"Duplicate clip_id in demo manifest: {record.clip_id}")
        self.records.append(record)

    def get_approved_only(self) -> List[DemoSampleRecord]:
        """Strictly exclude DEMO_ONLY_NOT_VALIDATED, PENDING_REVIEW, QUARANTINED, REJECTED."""
        return [r for r in self.records if r.review_status == "APPROVED"]


def build_campaign_target_report(records: List[DemoSampleRecord]) -> Dict[str, Any]:
    """Build 15-sample campaign target vs actual report without fabricating data."""
    cats: Dict[str, Dict[str, int]] = {
        cat: {"target": tgt, "collected": 0, "approved": 0, "shortage": tgt}
        for cat, tgt in PHASE09_CAMPAIGN_TARGETS.items()
    }
    for r in records:
        if r.category in cats:
            cats[r.category]["collected"] += 1
            if r.review_status == "APPROVED":
                cats[r.category]["approved"] += 1
    for c in cats.values():
        c["shortage"] = max(0, c["target"] - c["approved"])

    return {
        "phase": "0.9",
        "total_target": sum(PHASE09_CAMPAIGN_TARGETS.values()),
        "total_collected": sum(c["collected"] for c in cats.values()),
        "total_approved": sum(c["approved"] for c in cats.values()),
        "total_shortage": sum(c["shortage"] for c in cats.values()),
        "categories": cats,
    }
