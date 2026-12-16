"""Phase 0.8 Dataset Quality tests."""

from __future__ import annotations

from eval.dataset_quality import analyze_dataset_quality


def test_dataset_quality_empty_reports_seven_warnings():
    q = analyze_dataset_quality([])
    assert q["total_records"] == 0
    assert q["warning_count"] == 7
