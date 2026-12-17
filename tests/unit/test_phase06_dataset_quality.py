"""Phase 0.6C & 0.6D: Dataset quality, balance, and duplicate detection tests."""

from __future__ import annotations

from eval.acquisition import AcquisitionRecord, PermissionRecord
from eval.annotation_workflow import ClipAnnotationBundle, ModalityAnnotation
from eval.dataset_quality import analyze_dataset_quality, detect_duplicates


def _rec(cid: str, sid: str, cat: str = "falls_collapse") -> AcquisitionRecord:
    return AcquisitionRecord(
        clip_id=cid,
        source_id=sid,
        source_type="consented_staged_adult",
        category=cat,
        acquisition_date="2026-12-16",
        status="APPROVED",
        video_available=True,
        audio_available=True,
        annotation_complete=True,
        permission=PermissionRecord(
            source_ownership_verified=True,
            access_permission=True,
            ml_development_permission=True,
            retention_permission=True,
            annotation_eval_permission=True,
            licence_id="CC-BY-4.0",
            evidence_ref="ev-001",
            reviewer_id="rev_01",
        ),
    )


def test_empty_dataset_quality_report():
    q = analyze_dataset_quality([])
    assert q["total_records"] == 0
    assert q["category_report"]["total_shortage"] == 100
    assert q["warning_count"] == 7


def test_source_concentration_and_unresolved_disagreement_warnings():
    recs = [_rec(f"c_{i}", "same_src") for i in range(6)]
    b = ClipAnnotationBundle("c_0", "falls_collapse")
    b.add_annotation(ModalityAnnotation("c_0", "a1", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse"))
    b.add_annotation(ModalityAnnotation("c_0", "a2", "fall_or_collapse", "scream_or_distress", "ALERT", "falls_collapse"))

    q = analyze_dataset_quality(recs, annotation_bundles=[b])
    assert any(w.startswith("excessive_source_concentration:same_src") for w in q["warnings"])
    assert q["annotation_summary"]["unresolved_disagreements"] == 1


def test_exact_and_heuristic_duplicate_detection():
    entries = [
        {"clip_id": "c1", "sha256": "abc", "fingerprint": [1.0, 0.0, 0.0]},
        {"clip_id": "c2", "sha256": "abc", "fingerprint": [1.0, 0.0, 0.0]},
        {"clip_id": "c3", "sha256": "def", "fingerprint": [0.99, 0.01, 0.0]},
        {"clip_id": "c1", "sha256": "ghi", "fingerprint": [0.0, 1.0, 0.0]},
    ]
    res = detect_duplicates(entries, near_dup_threshold=0.90)
    assert len(res.exact_checksum_duplicates) == 1
    assert "c1" in res.duplicate_clip_ids
    assert len(res.near_duplicate_candidates) == 2
    assert res.near_duplicate_candidates[0].is_heuristic is True
    assert res.near_duplicate_candidates[0].auto_delete is False
