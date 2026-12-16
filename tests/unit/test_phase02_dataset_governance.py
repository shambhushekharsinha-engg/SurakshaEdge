"""
Phase 0.2 — Dataset Governance, Manifest, Splitting & Validation Tests.
"""
from __future__ import annotations

from surakshaedge.eval.manifest import (
    ManifestRecord,
    example_placeholder_manifest,
    filter_approved,
)
from surakshaedge.eval.split_dataset import assign_splits
from surakshaedge.eval.validate_dataset import validate_manifest


def _approved_rec(cid: str, src: str, sha: str = "") -> ManifestRecord:
    return ManifestRecord(
        clip_id=cid,
        source_id=src,
        licence_name="CC-BY-4.0",
        permission_evidence="https://example.org/license",
        consent_status="CONSENTED_ADULT",
        review_status="APPROVED",
        checksum_sha256=sha or f"sha_{cid}",
    )


def test_filter_approved_excludes_quarantined_and_pending():
    recs = [
        _approved_rec("c1", "s1"),
        ManifestRecord(clip_id="c2", source_id="s2", review_status="QUARANTINED"),
        ManifestRecord(clip_id="c3", source_id="s3", review_status="PENDING_REVIEW"),
    ]
    approved = filter_approved(recs)
    assert [r.clip_id for r in approved] == ["c1"]


def test_placeholder_manifest_is_quarantined():
    ex = example_placeholder_manifest()
    assert ex[0]["review_status"] == "QUARANTINED"


def test_validate_manifest_catches_missing_licence_consent_and_duplicate_hash(tmp_path):
    m = tmp_path / "manifest.csv"
    m.write_text(
        "clip_id,source_id,licence_name,permission_evidence,consent_status,review_status,checksum_sha256\n"
        "c1,,CC-BY-4.0,ev,CONSENTED,APPROVED,abc123\n"
        "c2,s2,,,,APPROVED,abc123\n"
        "c3,s3,CC-BY-4.0,ev,CONSENTED,QUARANTINED,def456\n",
        encoding="utf-8",
    )
    rep = validate_manifest(str(m), check_files=False)
    assert rep["valid"] is False
    assert rep["quarantined_count"] == 1
    assert any("missing source_id" in e for e in rep["errors"])
    assert any("duplicate checksum_sha256" in e for e in rep["errors"])


def test_source_grouped_splitting_reproducible_and_no_leakage():
    recs = [
        _approved_rec("c1", "src1"),
        _approved_rec("c2", "src1"),
        _approved_rec("c3", "src2"),
        _approved_rec("c4", "src3"),
        _approved_rec("c5", "src4"),
        _approved_rec("c6", "src5"),
    ]
    s1 = assign_splits(recs, seed=42)
    s2 = assign_splits(recs, seed=42)
    assert s1 == s2
    assert s1["total_approved"] == 6
    # c1 and c2 share src1 -> must be in the same split
    for split_name, cids in s1["splits"].items():
        if "c1" in cids:
            assert "c2" in cids


def test_empty_split_returns_zero():
    res = assign_splits([])
    assert res["total_approved"] == 0
    assert res["counts"] == {"train": 0, "validation": 0, "test": 0}
