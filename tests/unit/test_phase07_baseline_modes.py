"""Phase 0.7 Baseline Modes tests."""

from __future__ import annotations

from eval.phase07_evaluation import EVALUATION_MODES, run_phase07_pipeline


def test_path_b_marks_all_four_modes_not_run_with_null_metrics():
    out = run_phase07_pipeline([])
    assert out["path"] == "PATH_B"
    assert out["real_world_baseline_status"] == "BLOCKED_NO_APPROVED_MEDIA"
    for mode in EVALUATION_MODES:
        assert out["mode_reports"][mode]["status"] == "NOT_RUN"
        assert out["mode_reports"][mode]["metrics"] is None
