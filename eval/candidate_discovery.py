"""Phase 0.10: 100-Clip Public Candidate Discovery, Rights Audit & Collection Report.

Provides:
- CandidateRecord & CandidateInventory with URL deduplication
- Fail-closed rights/licence/consent audit (never auto-approves)
- 7-category 100-clip target coverage & shortage reporting
- Strict separation of DEMO_ONLY_NOT_VALIDATED, PENDING_REVIEW, and APPROVED_EVALUATION
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from eval.pilot_ops import PILOT_CATEGORY_TARGETS

CANDIDATE_REVIEW_STATUSES = (
    "DEMO_ONLY_NOT_VALIDATED",
    "PENDING_REVIEW",
    "APPROVED_EVALUATION",
    "QUARANTINED",
    "REJECTED",
)


@dataclass
class CandidateRecord:
    """Single candidate video URL record for Phase 0.10 rights & suitability audit."""

    candidate_id: str
    direct_video_url: str
    platform: str
    title: Optional[str] = None
    creator_or_uploader: Optional[str] = None
    category_candidate: str = "UNCERTAIN"
    content_description: Optional[str] = None
    duration: Optional[float] = None
    resolution: Optional[str] = None
    audio_present: str = "unknown"  # yes | no | unknown
    video_present: str = "unknown"  # yes | no | unknown
    licence_name: Optional[str] = None
    licence_url_or_evidence: Optional[str] = None
    permission_scope: Optional[str] = None
    attribution_required: str = "unknown"  # yes | no | unknown
    commercial_use_allowed: str = "unknown"  # yes | no | unknown
    derivative_or_ml_use_status: str = "not_verified"  # allowed | prohibited | unclear | not_verified
    consent_status: str = "not_verified"  # verified | not_required | unknown | not_verified
    accessibility_status: str = "not_checked"  # accessible | unavailable | blocked | not_checked
    duplicate_status: str = "unique"  # unique | duplicate_url | near_duplicate
    review_status: str = "PENDING_REVIEW"
    reviewer_notes: str = ""


@dataclass
class RightsAuditResult:
    """Fail-closed result of candidate rights & evaluation eligibility audit."""

    eligible_for_evaluation: bool
    reasons: List[str] = field(default_factory=list)


def audit_candidate_rights(record: CandidateRecord) -> RightsAuditResult:
    """Fail closed if licence, permission scope, ML rights, or consent are missing/unverified."""
    reasons: List[str] = []
    if record.review_status == "DEMO_ONLY_NOT_VALIDATED":
        reasons.append("demo_only_not_validated")
    if not record.licence_name or not str(record.licence_name).strip():
        reasons.append("missing_licence_name")
    if not record.licence_url_or_evidence or not str(record.licence_url_or_evidence).strip():
        reasons.append("missing_licence_evidence")
    if not record.permission_scope or str(record.permission_scope).strip().lower() in ("unknown", ""):
        reasons.append("unknown_permission_scope")
    if record.derivative_or_ml_use_status != "allowed":
        reasons.append(f"ml_use_not_allowed:{record.derivative_or_ml_use_status}")
    if record.consent_status not in ("verified", "not_required"):
        reasons.append(f"consent_not_verified:{record.consent_status}")
    if record.accessibility_status != "accessible":
        reasons.append(f"not_accessible:{record.accessibility_status}")
    return RightsAuditResult(eligible_for_evaluation=(len(reasons) == 0), reasons=reasons)


class CandidateInventory:
    """Manages candidate URLs with strict URL deduplication and separation."""

    def __init__(self) -> None:
        self.records: List[CandidateRecord] = []
        self._seen_urls: set = set()
        self.duplicate_urls: List[str] = []

    def add(self, record: CandidateRecord) -> bool:
        """Add candidate if URL is unique; returns False and records duplicate if seen."""
        norm_url = record.direct_video_url.strip().rstrip("/")
        if norm_url in self._seen_urls:
            self.duplicate_urls.append(record.direct_video_url)
            return False
        self._seen_urls.add(norm_url)
        self.records.append(record)
        return True

    def get_approved_for_evaluation(self) -> List[CandidateRecord]:
        """Only return records that pass both APPROVED_EVALUATION status AND fail-closed rights audit."""
        return [
            r
            for r in self.records
            if r.review_status == "APPROVED_EVALUATION"
            and audit_candidate_rights(r).eligible_for_evaluation
        ]

    def get_demo_only(self) -> List[CandidateRecord]:
        return [r for r in self.records if r.review_status == "DEMO_ONLY_NOT_VALIDATED"]


def build_category_coverage_report(inventory: CandidateInventory) -> Dict[str, Any]:
    """Compute 7-category 100-clip target coverage and exact shortages."""
    cats: Dict[str, Dict[str, int]] = {
        cat: {"target": tgt, "candidates": 0, "approved_eval": 0, "shortage": tgt}
        for cat, tgt in PILOT_CATEGORY_TARGETS.items()
    }
    for r in inventory.records:
        if r.category_candidate in cats:
            cats[r.category_candidate]["candidates"] += 1
            if (
                r.review_status == "APPROVED_EVALUATION"
                and audit_candidate_rights(r).eligible_for_evaluation
            ):
                cats[r.category_candidate]["approved_eval"] += 1

    for c in cats.values():
        c["shortage"] = max(0, c["target"] - c["approved_eval"])

    return {
        "phase": "0.10",
        "total_target": sum(PILOT_CATEGORY_TARGETS.values()),
        "total_candidates": len(inventory.records),
        "total_approved_eval": sum(c["approved_eval"] for c in cats.values()),
        "total_shortage": sum(c["shortage"] for c in cats.values()),
        "categories": cats,
    }
