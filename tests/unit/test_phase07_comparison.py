"""Phase 0.7 Comparison & equivalence note tests."""

from __future__ import annotations

from eval.phase07_evaluation import run_phase07_pipeline


def test_fusion_and_multimodal_equivalence_documented():
    out = run_phase07_pipeline([])
    assert "same temporal coincidence gate" in out["fusion_multimodal_note"]
