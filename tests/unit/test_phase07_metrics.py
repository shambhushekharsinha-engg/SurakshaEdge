"""Phase 0.7 Metrics contract tests."""

from __future__ import annotations

from eval.phase07_evaluation import compute_three_tier_metrics


def test_three_tier_confusion_matrix_and_uncertain_exclusion():
    y_true = ["ALERT", "ADVISORY", "NONE", "NONE", "UNCERTAIN"]
    y_pred = ["ALERT", "NONE", "NONE", "ALERT", "NONE"]
    m = compute_three_tier_metrics(y_true, y_pred, observation_hours=2.0, event_latencies_ms=[120.0, 180.0])
    assert m["uncertain_excluded"] == 1
    assert m["confusion_matrix"]["ALERT"]["ALERT"] == 1
    assert m["confusion_matrix"]["NONE"]["ALERT"] == 1
    assert m["false_alerts"] == 1
    assert m["false_alerts_per_hour"] == 0.5
    assert m["event_latency_p50_ms"] == 180.0


def test_zero_denominators_return_null():
    m = compute_three_tier_metrics([], [], observation_hours=0.0)
    assert m["per_tier"]["ALERT"]["precision"] is None
    assert m["per_tier"]["ALERT"]["recall"] is None
    assert m["macro_f1"] is None
    assert m["false_alerts_per_hour"] is None
