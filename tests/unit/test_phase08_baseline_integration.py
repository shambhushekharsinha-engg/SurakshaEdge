"""Phase 0.8 Baseline Integration tests."""

from __future__ import annotations

from eval.media_intake import run_phase08_pipeline


def test_baseline_integration_blocks_without_approved_media():
    out = run_phase08_pipeline([])
    assert out["final_status"] == "PHASE08_SOFTWARE_PASS_DATA_BLOCKED"
    assert out["evaluation"]["real_world_baseline_status"] == "BLOCKED_NO_APPROVED_MEDIA"
