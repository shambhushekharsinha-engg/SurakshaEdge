"""
Phase 0.4 — Baseline Execution Gate & Insufficient Data Tests.
"""
from __future__ import annotations

from surakshaedge.eval.phase04_baseline import run_phase04_baseline
from surakshaedge.eval.validate_dataset import validate_manifest


def test_phase04_blocked_when_no_approved_media(tmp_path):
    m = tmp_path / "manifest.csv"
    m.write_text("clip_id,source_id,licence_name,permission_evidence,consent_status,review_status\n")
    res = run_phase04_baseline(str(m))
    assert res["status"] == "BLOCKED"
    assert res["manifest_checksum"] is not None


def test_phase04_insufficient_data_below_threshold(tmp_path):
    m = tmp_path / "manifest.csv"
    m.write_text(
        "clip_id,source_id,licence_name,permission_evidence,consent_status,review_status\n"
        "c1,s1,CC-BY-4.0,ok,CONSENTED,APPROVED\n"
    )
    res = run_phase04_baseline(str(m), min_approved=75)
    assert res["status"] == "INSUFFICIENT_DATA"


def test_expired_permission_counted_separately(tmp_path):
    m = tmp_path / "manifest.csv"
    m.write_text(
        "clip_id,source_id,licence_name,permission_evidence,consent_status,review_status\n"
        "c1,s1,CC-BY-4.0,ok,CONSENTED,EXPIRED\n"
    )
    rep = validate_manifest(str(m), check_files=False)
    assert rep["expired_count"] == 1
    assert rep["approved_count"] == 0
