"""Phase 0.27 tests for latency percentiles (INSUFFICIENT_SAMPLE_SIZE) and gates."""

from __future__ import annotations

from api.webcam import compute_latency_percentiles


def test_latency_percentiles_insufficient_samples():
    r0 = compute_latency_percentiles([])
    assert r0["p50_ms"] == "INSUFFICIENT_SAMPLE_SIZE"
    assert r0["p95_ms"] == "INSUFFICIENT_SAMPLE_SIZE"
    r1 = compute_latency_percentiles([12.5])
    assert r1["p50_ms"] == "INSUFFICIENT_SAMPLE_SIZE"


def test_latency_percentiles_valid_samples():
    r = compute_latency_percentiles([10.0, 20.0, 30.0, 40.0])
    assert r["sample_count"] == 4
    assert r["p50_ms"] == 30.0
    assert isinstance(r["p95_ms"], float)
