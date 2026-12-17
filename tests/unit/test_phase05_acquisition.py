"""Unit tests for Phase 0.5 Dataset Acquisition, Consent Governance & Annotation Workflow."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from eval.acquisition import (
    MIN_PILOT_CLIPS,
    AcquisitionBatch,
    AcquisitionRecord,
    PermissionRecord,
    build_seven_category_report,
    check_eligibility,
    freeze_dataset,
    sanitize_record_for_report,
)
from eval.annotation_workflow import (
    ClipAnnotationBundle,
    ModalityAnnotation,
)


def _valid_permission(**overrides) -> PermissionRecord:
    base = dict(
        source_ownership_verified=True,
        access_permission=True,
        ml_development_permission=True,
        retention_permission=True,
        annotation_eval_permission=True,
        redistribution_permission=False,
        participant_consent_required=True,
        participant_consent_obtained=True,
        consent_covers_research=True,
        consent_revoked=False,
        retention_deadline="2027-12-31T23:59:59Z",
        licence_id="CC-BY-4.0",
        licence_version="4.0",
        evidence_ref="ev-ref-001",
        reviewer_id="rev_01",
        reviewed_at="2026-12-16T10:00:00Z",
    )
    base.update(overrides)
    return PermissionRecord(**base)


def _make_record(
    clip_id: str = "clip_001",
    source_id: str = "src_001",
    category: str = "falls_collapse",
    status: str = "APPROVED",
    **perm_overrides,
) -> AcquisitionRecord:
    return AcquisitionRecord(
        clip_id=clip_id,
        source_id=source_id,
        source_type="consented_staged_adult",
        category=category,
        acquisition_date="2026-12-16",
        status=status,
        video_available=True,
        audio_available=True,
        annotation_complete=True,
        permission=_valid_permission(**perm_overrides),
    )


def test_valid_record_is_eligible():
    rec = _make_record()
    res = check_eligibility(rec, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res.eligible is True
    assert res.reasons == []


def test_pending_record_not_eligible_when_approved_required():
    rec = _make_record(status="PENDING_REVIEW")
    res = check_eligibility(rec, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res.eligible is False
    assert "status_not_approved:PENDING_REVIEW" in res.reasons


def test_quarantined_record_blocked():
    rec = _make_record(status="QUARANTINED")
    res = check_eligibility(rec)
    assert res.eligible is False
    assert "record_quarantined" in res.reasons


def test_revoked_consent_blocks_eligibility():
    rec = _make_record(consent_revoked=True)
    res = check_eligibility(rec)
    assert res.eligible is False
    assert "consent_revoked" in res.reasons


def test_expired_retention_deadline_blocks_eligibility():
    rec = _make_record(retention_deadline="2025-01-01T00:00:00Z")
    res = check_eligibility(rec, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res.eligible is False
    assert "retention_deadline_expired" in res.reasons


def test_missing_ml_dev_permission_blocks_eligibility():
    rec = _make_record(ml_development_permission=False)
    res = check_eligibility(rec)
    assert res.eligible is False
    assert "missing_ml_development_permission" in res.reasons


def test_missing_evidence_ref_blocks_eligibility():
    rec = _make_record(evidence_ref="")
    res = check_eligibility(rec)
    assert res.eligible is False
    assert "missing_permission_evidence_ref" in res.reasons


def test_state_transition_pending_to_approved_succeeds_when_eligible():
    rec = _make_record(status="PENDING_REVIEW")
    rec.transition_to(
        "APPROVED",
        reviewer_id="rev_01",
        reason="All checks passed",
        now=datetime(2026, 12, 16, tzinfo=timezone.utc),
    )
    assert rec.status == "APPROVED"
    assert len(rec.audit_history) == 1
    assert rec.audit_history[0]["to_status"] == "APPROVED"


def test_state_transition_pending_to_approved_fails_without_consent():
    rec = _make_record(status="PENDING_REVIEW", participant_consent_obtained=False)
    with pytest.raises(ValueError, match="eligibility checks failed"):
        rec.transition_to("APPROVED", reviewer_id="rev_01")


def test_invalid_state_transition_rejected_to_approved_raises():
    rec = _make_record(status="REJECTED")
    with pytest.raises(ValueError, match="not permitted"):
        rec.transition_to("APPROVED", reviewer_id="rev_01")


def test_batch_rejects_duplicate_clip_id():
    batch = AcquisitionBatch(batch_id="b1", created_at="2026-12-16T00:00:00Z")
    batch.add_record(_make_record("clip_001"))
    with pytest.raises(ValueError, match="Duplicate clip_id"):
        batch.add_record(_make_record("clip_001"))


def test_seven_category_tracker_empty():
    report = build_seven_category_report([])
    assert report["total_target"] == 100
    assert report["min_usable_threshold"] == 75
    assert report["total_approved"] == 0
    assert report["total_shortage"] == 100
    assert report["meets_min_threshold"] is False


def test_seven_category_tracker_counts_statuses_and_modalities():
    r1 = _make_record("c1", "s1", "falls_collapse", "APPROVED")
    r2 = _make_record("c2", "s2", "falls_collapse", "QUARANTINED")
    r2.audio_available = False
    report = build_seven_category_report([r1, r2], now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    fc = report["categories"]["falls_collapse"]
    assert fc["acquired"] == 2
    assert fc["approved"] == 1
    assert fc["quarantined"] == 1
    assert fc["shortage"] == 17
    assert fc["both_modalities"] == 1
    assert fc["video_only"] == 1


def test_annotation_requires_uncertain_reason():
    with pytest.raises(ValueError, match="uncertainty_reason"):
        ModalityAnnotation(
            clip_id="c1",
            annotator_id="ann_01",
            visual_evidence="uncertain_visual",
            audio_evidence="silence",
            incident_tier="NONE",
            category="normal_walking_interaction",
        )


def test_annotation_with_uncertain_reason_succeeds():
    ann = ModalityAnnotation(
        clip_id="c1",
        annotator_id="ann_01",
        visual_evidence="uncertain_visual",
        audio_evidence="silence",
        incident_tier="UNCERTAIN",
        category="normal_walking_interaction",
        uncertainty_reason="Heavy occlusion in frame",
    )
    assert ann.incident_tier == "UNCERTAIN"


def test_critical_category_requires_two_reviewers():
    bundle = ClipAnnotationBundle(clip_id="c1", category="falls_collapse")
    bundle.add_annotation(
        ModalityAnnotation(
            clip_id="c1",
            annotator_id="ann_01",
            visual_evidence="fall_or_collapse",
            audio_evidence="scream_or_distress",
            incident_tier="ALERT",
            category="falls_collapse",
        )
    )
    comp = bundle.check_completeness()
    assert comp["complete"] is False
    assert comp["requires_two_reviewers"] is True


def test_disagreement_blocks_until_resolved():
    bundle = ClipAnnotationBundle(clip_id="c1", category="falls_collapse")
    bundle.add_annotation(
        ModalityAnnotation(
            clip_id="c1",
            annotator_id="ann_01",
            visual_evidence="fall_or_collapse",
            audio_evidence="scream_or_distress",
            incident_tier="ALERT",
            category="falls_collapse",
        )
    )
    bundle.add_annotation(
        ModalityAnnotation(
            clip_id="c1",
            annotator_id="ann_02",
            visual_evidence="fall_or_collapse",
            audio_evidence="silence",
            incident_tier="ADVISORY",
            category="falls_collapse",
        )
    )
    comp = bundle.check_completeness()
    assert comp["complete"] is False
    assert comp["has_unresolved_disagreement"] is True

    bundle.resolve_disagreement(
        reviewer_id="rev_01",
        final_visual_evidence="fall_or_collapse",
        final_audio_evidence="silence",
        final_incident_tier="ADVISORY",
        resolution_notes="Confirmed no scream in audio track",
    )
    comp2 = bundle.check_completeness()
    assert comp2["complete"] is True
    assert comp2["has_unresolved_disagreement"] is False


def test_duplicate_annotator_rejected():
    bundle = ClipAnnotationBundle(clip_id="c1", category="sports_exercise")
    ann = ModalityAnnotation(
        clip_id="c1",
        annotator_id="ann_01",
        visual_evidence="sports_exercise",
        audio_evidence="cheering",
        incident_tier="NONE",
        category="sports_exercise",
    )
    bundle.add_annotation(ann)
    with pytest.raises(ValueError, match="already annotated"):
        bundle.add_annotation(ann)


def test_freeze_dataset_blocks_below_75():
    recs = [_make_record(f"c_{i}", f"s_{i}") for i in range(10)]
    res = freeze_dataset(recs, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res["status"] == "BLOCKED"
    assert res["approved_eligible_count"] == 10
    assert res["min_required"] == MIN_PILOT_CLIPS


def test_freeze_dataset_succeeds_at_75_plus():
    recs = [_make_record(f"c_{i}", f"s_{i}") for i in range(80)]
    res = freeze_dataset(recs, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res["status"] == "FROZEN"
    assert res["approved_eligible_count"] == 80
    assert res["test_split_locked"] is True
    assert sum(res["split_counts"].values()) == 80


def test_sanitize_record_strips_evidence_ref_and_notes():
    rec = _make_record()
    rec.notes = "Private participant note"
    sanitized = sanitize_record_for_report(rec)
    assert "evidence_ref" not in sanitized["permission"]
    assert "notes" not in sanitized
