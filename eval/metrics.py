"""
SurakshaEdge — Evaluation Data Contract & Metrics (Phase 0.1)

Provides:
  - EvaluationRecord dataclass (13-field contract + operational status)
  - 3-tier classification metrics (ALERT, ADVISORY, NONE; UNCERTAIN excluded)
  - Operational metrics (false alerts/hour, missed-event rate, latency, failure/missing rates)
  - Latency percentile helpers (p50, p95, p99, mean)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence

EVAL_TIERS = ("ALERT", "ADVISORY", "NONE")
SUPPORTED_TIERS = ("ALERT", "ADVISORY", "NONE", "UNCERTAIN")


@dataclass
class EvaluationRecord:
    clip_id: str
    source_id: str = ""
    split: str = "test"
    expected_tier: str = "NONE"
    predicted_tier: str = "NONE"
    visual_evidence: bool = False
    audio_evidence: bool = False
    event_start: float = 0.0
    event_end: float = 0.0
    predicted_event_time: Optional[float] = None
    confidence: float = 0.0
    ground_truth: str = ""
    notes: str = ""
    # Operational / diagnostic metadata
    status: str = "OK"  # OK | MISSING_MEDIA | MODEL_UNAVAILABLE | INFERENCE_ERROR
    audio_mode: str = "unknown"  # mfcc_cnn | energy_fallback_heuristic | none
    monitoring_duration_s: float = 0.0
    detection_latency_s: Optional[float] = None
    inference_ms: List[float] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d.pop("inference_ms", None)
        return d


def _safe_div(num: float, den: float) -> Optional[float]:
    return (num / den) if den > 0 else None


def compute_latency_stats(values_ms: Sequence[float]) -> Dict[str, Optional[float]]:
    """Compute p50, p95, p99, and mean in ms. Returns None values if empty."""
    if not values_ms:
        return {"p50": None, "p95": None, "p99": None, "mean": None}
    s = sorted(float(v) for v in values_ms)
    n = len(s)

    def pct(p: float) -> float:
        k = (n - 1) * p / 100.0
        f = int(k)
        c = min(f + 1, n - 1)
        return s[f] + (s[c] - s[f]) * (k - f)

    return {
        "p50": round(pct(50), 3),
        "p95": round(pct(95), 3),
        "p99": round(pct(99), 3),
        "mean": round(sum(s) / n, 3),
    }


def compute_classification_metrics(records: Sequence[EvaluationRecord]) -> Dict[str, Any]:
    """
    Compute 3x3 confusion matrix and per-tier precision, recall, F1, macro-F1, weighted-F1.
    Excludes UNCERTAIN and non-OK records from classification denominators.
    Undefined metrics (0 denominator) are returned as None (never 0.0).
    """
    matrix: Dict[str, Dict[str, int]] = {
        exp: {pred: 0 for pred in EVAL_TIERS} for exp in EVAL_TIERS
    }
    valid = [
        r for r in records
        if r.status == "OK" and r.expected_tier in EVAL_TIERS and r.predicted_tier in EVAL_TIERS
    ]
    uncertain_count = sum(1 for r in records if r.expected_tier == "UNCERTAIN")

    for r in valid:
        matrix[r.expected_tier][r.predicted_tier] += 1

    per_tier: Dict[str, Dict[str, Any]] = {}
    f1_values: List[float] = []
    weighted_sum = 0.0
    total_support = len(valid)

    for tier in EVAL_TIERS:
        tp = matrix[tier][tier]
        fp = sum(matrix[other][tier] for other in EVAL_TIERS if other != tier)
        fn = sum(matrix[tier][other] for other in EVAL_TIERS if other != tier)
        support = tp + fn

        prec = _safe_div(tp, tp + fp)
        rec = _safe_div(tp, tp + fn)
        f1 = (2 * prec * rec / (prec + rec)) if (prec is not None and rec is not None and (prec + rec) > 0) else None

        per_tier[tier] = {
            "support": support,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(prec, 4) if prec is not None else None,
            "recall": round(rec, 4) if rec is not None else None,
            "f1": round(f1, 4) if f1 is not None else None,
        }
        if f1 is not None:
            f1_values.append(f1)
            weighted_sum += f1 * support

    macro_f1 = round(sum(f1_values) / len(f1_values), 4) if f1_values else None
    weighted_f1 = round(weighted_sum / total_support, 4) if (total_support > 0 and f1_values) else None

    return {
        "evaluated_ok": len(valid),
        "uncertain_excluded": uncertain_count,
        "confusion_matrix": matrix,
        "per_tier": per_tier,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
    }


def compute_operational_metrics(records: Sequence[EvaluationRecord]) -> Dict[str, Any]:
    """Compute operational metrics: false alerts/hr, missed-event rate, latency, failure/missing rates."""
    total = len(records)
    missing = sum(1 for r in records if r.status == "MISSING_MEDIA")
    failed = sum(1 for r in records if r.status in ("MODEL_UNAVAILABLE", "INFERENCE_ERROR"))
    ok_records = [r for r in records if r.status == "OK" and r.expected_tier in EVAL_TIERS]

    duration_s = sum(max(0.0, r.monitoring_duration_s) for r in ok_records)
    false_alerts = sum(1 for r in ok_records if r.expected_tier == "NONE" and r.predicted_tier == "ALERT")
    pos_alerts = [r for r in ok_records if r.expected_tier == "ALERT"]
    missed_alerts = sum(1 for r in pos_alerts if r.predicted_tier != "ALERT")

    false_alerts_per_hour = (
        round(false_alerts / (duration_s / 3600.0), 4) if duration_s > 0 else None
    )
    missed_event_rate = _safe_div(missed_alerts, len(pos_alerts))
    latencies_s = [
        r.detection_latency_s for r in ok_records
        if r.expected_tier == "ALERT" and r.predicted_tier == "ALERT" and r.detection_latency_s is not None
    ]

    return {
        "total_records": total,
        "monitoring_duration_s": round(duration_s, 2),
        "false_alerts": false_alerts,
        "false_alerts_per_hour": false_alerts_per_hour,
        "missed_event_rate": round(missed_event_rate, 4) if missed_event_rate is not None else None,
        "detection_latency_s": compute_latency_stats(latencies_s),
        "missing_data_rate": round(missing / total, 4) if total > 0 else None,
        "inference_failure_rate": round(failed / total, 4) if total > 0 else None,
    }
