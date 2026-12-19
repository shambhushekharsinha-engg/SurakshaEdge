"""Phase 0.10 Candidate Discovery & Rights Audit tests."""

from __future__ import annotations

from eval.candidate_discovery import (
    CandidateInventory,
    CandidateRecord,
    audit_candidate_rights,
    build_category_coverage_report,
)


def _cand(cid: str = "c1", url: str = "https://www.pexels.com/video/test-1/", **kw) -> CandidateRecord:
    base = dict(
        candidate_id=cid,
        direct_video_url=url,
        platform="pexels",
        category_candidate="falls_collapse",
        licence_name="Pexels License",
        licence_url_or_evidence="https://www.pexels.com/license/",
        permission_scope="ml_eval",
        derivative_or_ml_use_status="allowed",
        consent_status="verified",
        accessibility_status="accessible",
        review_status="APPROVED_EVALUATION",
    )
    base.update(kw)
    return CandidateRecord(**base)


def test_url_deduplication():
    inv = CandidateInventory()
    assert inv.add(_cand("c1", "https://www.pexels.com/video/test-1/")) is True
    assert inv.add(_cand("c2", "https://www.pexels.com/video/test-1")) is False
    assert len(inv.records) == 1
    assert len(inv.duplicate_urls) == 1


def test_missing_licence_evidence_fails_closed():
    rec = _cand(licence_url_or_evidence="")
    res = audit_candidate_rights(rec)
    assert res.eligible_for_evaluation is False
    assert "missing_licence_evidence" in res.reasons


def test_unknown_permission_scope_fails_closed():
    rec = _cand(permission_scope="unknown")
    res = audit_candidate_rights(rec)
    assert res.eligible_for_evaluation is False
    assert "unknown_permission_scope" in res.reasons


def test_demo_and_evaluation_separation():
    inv = CandidateInventory()
    inv.add(_cand("c1", "https://www.pexels.com/video/a-1/", review_status="DEMO_ONLY_NOT_VALIDATED"))
    inv.add(_cand("c2", "https://www.pexels.com/video/b-2/", review_status="APPROVED_EVALUATION"))
    assert len(inv.get_demo_only()) == 1
    assert len(inv.get_approved_for_evaluation()) == 1
    assert inv.get_approved_for_evaluation()[0].candidate_id == "c2"


def test_category_coverage_and_shortage():
    inv = CandidateInventory()
    inv.add(_cand("c1", "https://www.pexels.com/video/a-1/", category_candidate="falls_collapse"))
    rep = build_category_coverage_report(inv)
    assert rep["total_target"] == 100
    assert rep["total_approved_eval"] == 1
    assert rep["total_shortage"] == 99
    assert rep["categories"]["falls_collapse"]["shortage"] == 17
