"""
Phase 0.3 — Pilot Collection, Media Inspection, Annotation & Splitting Tests.
"""
from __future__ import annotations

import numpy as np
import soundfile as sf

from surakshaedge.eval.manifest import ManifestRecord
from surakshaedge.eval.pilot_ops import (
    AnnotationRecord,
    build_pilot_inventory,
    check_annotator_agreement,
    inspect_media_file,
    quarantine_record,
)
from surakshaedge.eval.split_dataset import assign_splits


def test_inspect_audio_only_and_corrupt_media(tmp_path):
    wav = tmp_path / "audio_only.wav"
    sf.write(str(wav), np.zeros(16000, dtype=np.float32), 16000)
    info = inspect_media_file(wav)
    assert info["exists"] is True
    assert info["corrupt"] is False
    assert info["audio_available"] is True
    assert info["video_available"] is False
    assert len(info["checksum_sha256"]) == 64

    corrupt = tmp_path / "bad.mp4"
    corrupt.write_bytes(b"not_a_video")
    bad_info = inspect_media_file(corrupt)
    assert bad_info["corrupt"] is True
    assert bad_info["video_available"] is False


def test_quarantine_and_inventory_shortages():
    r1 = ManifestRecord(
        clip_id="c1", source_id="s1", licence_name="CC-BY-4.0",
        permission_evidence="ok", consent_status="CONSENTED",
        review_status="APPROVED", video_available=True, audio_available=True,
    )
    r2 = quarantine_record(ManifestRecord(clip_id="c2", source_id="s2"), "unclear licence")
    inv = build_pilot_inventory([r1, r2], category_map={"c1": "falls_collapse"})
    assert inv["total_approved"] == 1
    assert inv["status_counts"]["QUARANTINED"] == 1
    assert inv["modality_coverage"]["both"] == 1
    assert inv["category_composition"]["falls_collapse"]["shortage"] == 17


def test_annotation_validation_and_two_reviewer_agreement():
    a1 = AnnotationRecord("c1", "ann1", True, False, "ADVISORY", 1.0, 3.0)
    a2 = AnnotationRecord("c1", "ann2", True, True, "ALERT", 1.0, 3.0)
    assert a1.is_valid() is True
    agr = check_annotator_agreement(a1, a2)
    assert agr["agreed"] is False
    assert "tier" in agr["disagreements"] and "audio" in agr["disagreements"]

    uncertain_no_reason = AnnotationRecord("c2", "ann1", False, False, "UNCERTAIN")
    assert uncertain_no_reason.is_valid() is False


def test_partial_dataset_split_excludes_unapproved():
    recs = [
        ManifestRecord(
            clip_id=f"c{i}", source_id=f"s{i}", licence_name="CC-BY-4.0",
            permission_evidence="ok", consent_status="CONSENTED", review_status="APPROVED",
        )
        for i in range(4)
    ] + [ManifestRecord(clip_id="c_q", source_id="s_q", review_status="QUARANTINED")]
    res = assign_splits(recs, seed=42)
    assert res["total_approved"] == 4
    all_ids = res["splits"]["train"] + res["splits"]["validation"] + res["splits"]["test"]
    assert "c_q" not in all_ids
