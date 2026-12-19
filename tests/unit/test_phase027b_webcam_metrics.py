"""Phase 0.27B tests for wired latency percentiles and session reset."""

from __future__ import annotations

from api.webcam import compute_latency_percentiles, reset_webcam_session, webcam_status


def test_latency_percentiles_rejects_nan_inf_negative():
    res = compute_latency_percentiles([-5.0, float("nan"), float("inf"), 10.0])
    assert res["sample_count"] == 1
    assert res["p50_ms"] == "INSUFFICIENT_SAMPLE_SIZE"


def test_reset_session_and_status_exposes_latency_percentiles():
    reset_res = reset_webcam_session()
    assert reset_res["status"] == "reset"
    st = webcam_status()
    assert "latency_percentiles" in st
    assert st["latency_percentiles"]["p50_ms"] == "INSUFFICIENT_SAMPLE_SIZE"
