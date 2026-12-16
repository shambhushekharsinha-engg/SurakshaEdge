# Baseline Metrics Definitions

Implemented in `eval/phase07_evaluation.py` (`compute_three_tier_metrics()`).

- **Tiers**: `ALERT`, `ADVISORY`, `NONE`. `UNCERTAIN` ground truth is excluded from P/R/F1 and counted separately.
- **Zero Denominators**: Precision, recall, F1, and `false_alerts_per_hour` return `null` (`None`) when denominators are zero.
- **False Alerts / Hour**: `(NONE->ALERT + ADVISORY->ALERT) / observation_hours`.
- **Event Latency**: `p50` of matched event detection latencies in milliseconds.
