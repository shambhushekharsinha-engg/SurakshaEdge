"""Phase 0.6A: Permission revocation, consent withdrawal, and evaluation recheck tests."""

from __future__ import annotations

from datetime import datetime, timezone

from eval.acquisition import (
    AcquisitionRecord,
    PermissionRecord,
    check_eligibility,
    freeze_dataset,
    sanitize_record_for_report,
)
from eval.freeze_registry import (
    FreezeRegistry,
    revoke_permission,
    validate_evaluation_inputs,
    withdraw_consent,
)


def _make_rec(clip_id: str, source_id: str, **perm_overrides) -> AcquisitionRecord:
    perm_kw = dict(
        source_ownership_verified=True,
        access_permission=True,
        ml_development_permission=True,
        retention_permission=True,
        annotation_eval_permission=True,
        participant_consent_required=True,
        participant_consent_obtained=True,
        consent_covers_research=True,
        retention_deadline="2027-12-31T23:59:59Z",
        licence_id="CC-BY-4.0",
        evidence_ref="ev-001",
        reviewer_id="rev_01",
    )
    perm_kw.update(perm_overrides)
    return AcquisitionRecord(
        clip_id=clip_id,
        source_id=source_id,
        source_type="consented_staged_adult",
        category="falls_collapse",
        acquisition_date="2026-12-16",
        status="APPROVED",
        video_available=True,
        audio_available=True,
        annotation_complete=True,
        permission=PermissionRecord(**perm_kw),
    )


def test_valid_permissions_remain_eligible():
    rec = _make_rec("c1", "s1")
    res = check_eligibility(rec, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res.eligible is True


def test_missing_ml_permission_blocks_eligibility():
    rec = _make_rec("c1", "s1", ml_development_permission=False)
    res = check_eligibility(rec)
    assert res.eligible is False
    assert "missing_ml_development_permission" in res.reasons


def test_expired_permission_blocks_freezing():
    recs = [_make_rec(f"c_{i}", f"s_{i}", retention_deadline="2025-01-01T00:00:00Z") for i in range(80)]
    res = freeze_dataset(recs, now=datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert res["status"] == "BLOCKED"
    assert res["approved_eligible_count"] == 0


def test_revoked_permission_flags_frozen_dataset_and_blocks_eval():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    freeze = freeze_dataset(recs, dataset_version="pilot-v0.6-rev", now=now)
    assert freeze["status"] == "FROZEN"

    reg = FreezeRegistry()
    reg.register_freeze(freeze)

    affected = revoke_permission(recs[0], reviewer_id="rev_01", reason="uploader_request", registry=reg, now=now)
    assert "pilot-v0.6-rev" in affected
    assert freeze["invalidated"] is True
    assert freeze["status"] == "INVALIDATED_PERMISSION_REVOKED"

    eval_check = validate_evaluation_inputs(freeze, recs, split_name="validation", now=now)
    assert eval_check.valid is False
    assert eval_check.status == "INVALID_FREEZE"


def test_consent_withdrawal_flags_frozen_dataset():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    freeze = freeze_dataset(recs, dataset_version="pilot-v0.6-cw", now=now)
    reg = FreezeRegistry()
    reg.register_freeze(freeze)

    affected = withdraw_consent(recs[1], reviewer_id="rev_01", reason="participant_withdrew", registry=reg, now=now)
    assert "pilot-v0.6-cw" in affected
    assert recs[1].permission.consent_revoked is True
    assert freeze["status"] == "INVALIDATED_CONSENT_WITHDRAWN"


def test_permission_evidence_not_leaked_in_sanitized_report():
    rec = _make_rec("c1", "s1", evidence_ref="/private/consent/form.pdf")
    sanitized = sanitize_record_for_report(rec)
    assert "evidence_ref" not in sanitized["permission"]
