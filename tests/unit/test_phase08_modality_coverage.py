"""Phase 0.8 Modality Coverage tests."""

from __future__ import annotations

from eval.acquisition import AcquisitionRecord, PermissionRecord
from eval.media_intake import assess_modality_coverage


def test_modality_coverage_counts_and_mode_suitability():
    r1 = AcquisitionRecord("c1", "s1", "consented_staged_adult", "falls_collapse", "2026-12-16", video_available=True, audio_available=True, permission=PermissionRecord())
    r2 = AcquisitionRecord("c2", "s2", "consented_staged_adult", "falls_collapse", "2026-12-16", video_available=True, audio_available=False, permission=PermissionRecord())
    r3 = AcquisitionRecord("c3", "s3", "consented_staged_adult", "falls_collapse", "2026-12-16", video_available=False, audio_available=True, permission=PermissionRecord())
    cov = assess_modality_coverage([r1, r2, r3])
    assert cov["counts"] == {"both": 1, "video_only": 1, "audio_only": 1, "neither": 0}
    assert cov["mode_suitability"]["vision_only"]["eligible_count"] == 2
    assert cov["mode_suitability"]["audio_only"]["eligible_count"] == 2
    assert cov["mode_suitability"]["fusion"]["eligible_count"] == 1
