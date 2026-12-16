"""Phase 0.7 Reproducibility metadata tests."""

from __future__ import annotations

from eval.phase07_evaluation import build_reproducibility_metadata


def test_reproducibility_metadata_complete_and_distinguishes_audio_mode():
    meta_fb = build_reproducibility_metadata("v0.7", "abc", "def", "audio_only", "test", True, False)
    assert meta_fb["audio_mode"] == "heuristic_energy_fallback"
    assert meta_fb["metric_definitions_version"] == "0.7.0"

    meta_cnn = build_reproducibility_metadata("v0.7", "abc", "def", "audio_only", "test", True, True)
    assert meta_cnn["audio_mode"] == "trained_mfcc_cnn"
