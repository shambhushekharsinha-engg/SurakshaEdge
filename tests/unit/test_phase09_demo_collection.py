"""Phase 0.9 Controlled Data Collection Campaign tests."""

from __future__ import annotations

import pytest

from eval.acquisition import freeze_dataset
from eval.demo_collection import (
    DemoManifest,
    DemoSampleRecord,
    build_campaign_target_report,
    validate_demo_provenance,
)


def _sample(cid: str = "demo_01", status: str = "DEMO_ONLY_NOT_VALIDATED", **kw) -> DemoSampleRecord:
    base = dict(
        clip_id=cid,
        source_url="https://example.com/clip",
        creator="creator_01",
        licence="CC-BY-4.0",
        licence_evidence="ev-001",
        permission_scope="ml_eval",
        consent_status="OBTAINED",
        sha256="a" * 64,
        duration_seconds=12.5,
        video_available=True,
        audio_available=True,
        category="falls_collapse",
        review_status=status,
    )
    base.update(kw)
    return DemoSampleRecord(**base)


def test_missing_provenance_fails_closed():
    bad = _sample(licence_evidence="")
    res = validate_demo_provenance(bad)
    assert res.valid is False
    assert "missing_licence_evidence" in res.reasons


def test_demo_samples_cannot_enter_approved_cohort_or_freeze():
    manifest = DemoManifest()
    s = _sample(status="DEMO_ONLY_NOT_VALIDATED")
    manifest.add(s)
    assert manifest.get_approved_only() == []

    acq_recs = [s.to_acquisition_record("src_01", "2026-12-16")]
    assert acq_recs[0].status == "PENDING_REVIEW"
    freeze = freeze_dataset(acq_recs)
    assert freeze["status"] == "BLOCKED"
    assert freeze["approved_eligible_count"] == 0


def test_campaign_target_report_sums_to_15():
    rep = build_campaign_target_report([_sample()])
    assert rep["total_target"] == 15
    assert rep["total_collected"] == 1
    assert rep["total_approved"] == 0
    assert rep["total_shortage"] == 15


def test_duplicate_clip_id_rejected_in_demo_manifest():
    m = DemoManifest()
    m.add(_sample("d1"))
    with pytest.raises(ValueError, match="Duplicate clip_id"):
        m.add(_sample("d1"))
