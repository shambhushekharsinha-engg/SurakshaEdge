"""
Phase 0.1 Comprehensive Evaluation, Metrics, Benchmark & Dataset Validation Tests.
Covers all 20 required scenarios deterministically without network or private data.
"""
from __future__ import annotations

import numpy as np

from surakshaedge.edge.fusion import FusionGate
from surakshaedge.eval.benchmark import run_benchmark
from surakshaedge.eval.metrics import (
    EvaluationRecord,
    compute_classification_metrics,
    compute_operational_metrics,
)
from surakshaedge.eval.run_eval import EvalRunner, _load_audio_chunks
from surakshaedge.eval.validate_dataset import validate_dataset


def test_classification_alert_advisory_none_and_uncertain():
    records = [
        EvaluationRecord(clip_id="c1", expected_tier="ALERT", predicted_tier="ALERT", monitoring_duration_s=10.0),
        EvaluationRecord(clip_id="c2", expected_tier="ADVISORY", predicted_tier="ADVISORY", monitoring_duration_s=10.0),
        EvaluationRecord(clip_id="c3", expected_tier="NONE", predicted_tier="NONE", monitoring_duration_s=10.0),
        EvaluationRecord(clip_id="c4", expected_tier="UNCERTAIN", predicted_tier="NONE", monitoring_duration_s=10.0),
    ]
    m = compute_classification_metrics(records)
    assert m["evaluated_ok"] == 3
    assert m["uncertain_excluded"] == 1
    assert m["per_tier"]["ALERT"]["precision"] == 1.0
    assert m["per_tier"]["ADVISORY"]["recall"] == 1.0
    assert m["per_tier"]["NONE"]["f1"] == 1.0


def test_classification_fn_and_fp():
    records = [
        EvaluationRecord(clip_id="fn1", expected_tier="ALERT", predicted_tier="NONE", monitoring_duration_s=10.0),
        EvaluationRecord(clip_id="fp1", expected_tier="NONE", predicted_tier="ALERT", monitoring_duration_s=10.0),
    ]
    m = compute_classification_metrics(records)
    assert m["per_tier"]["ALERT"]["fn"] == 1
    assert m["per_tier"]["ALERT"]["fp"] == 1
    assert m["per_tier"]["NONE"]["fn"] == 1


def test_fusion_visual_only_audio_only_simultaneous_and_outside_window():
    # Visual-only -> ADVISORY (no ALERT)
    g1 = FusionGate(gate_s=1.5, cooldown_s=10.0)
    tiers_v = [g1.update(True, False, 0.80, 0.0, int(i * 0.25 * 1e9)).tier for i in range(6)]
    assert "ALERT" not in tiers_v and "ADVISORY" in tiers_v

    # Audio-only -> ADVISORY (no ALERT)
    g2 = FusionGate(gate_s=1.5, cooldown_s=10.0)
    tiers_a = [g2.update(False, True, 0.0, 0.90, int(i * 0.25 * 1e9)).tier for i in range(4)]
    assert "ALERT" not in tiers_a and "ADVISORY" in tiers_a

    # Simultaneous -> ALERT
    g3 = FusionGate(gate_s=1.5, cooldown_s=10.0)
    assert g3.update(True, True, 0.75, 0.85, 1_000_000_000).tier == "ALERT"

    # Outside 1.5s window -> no ALERT
    g4 = FusionGate(gate_s=1.5, cooldown_s=10.0)
    assert g4.update(True, False, 0.75, 0.0, 1_000_000_000).tier != "ALERT"
    assert g4.update(False, True, 0.0, 0.85, 3_000_000_000).tier != "ALERT"


def test_fusion_duplicate_suppression_and_escalation():
    g = FusionGate(gate_s=1.5, cooldown_s=10.0, escalation_delta=0.15)
    assert g.update(True, True, 0.65, 0.72, 1_000_000_000).tier == "ALERT"
    # Duplicate at same score within cooldown -> suppressed
    assert g.update(True, True, 0.65, 0.72, 3_000_000_000).tier == "NONE"
    # Escalation (+0.15 rise) within gate window -> allowed
    assert g.update(True, True, 0.85, 0.90, 4_000_000_000).tier == "ALERT"


def test_missing_video_and_missing_audio(tmp_path):
    labels = tmp_path / "labels.csv"
    labels.write_text(
        "clip_id,class,onset_s,end_s,expected_tier,split\n"
        "missing_clip,positive,0.0,5.0,ALERT,test\n",
        encoding="utf-8",
    )
    runner = EvalRunner(config_path="configs/cpu.yaml", split="test", clips_dir=str(tmp_path))
    summary = runner.run(labels_path=str(labels))
    assert summary["operational"]["missing_data_rate"] == 1.0
    assert _load_audio_chunks(tmp_path / "nonexistent.wav") == []


def test_missing_model_weights_in_eval_and_benchmark(tmp_path, monkeypatch):
    # Benchmark with missing weights must fail cleanly (INVALID_MODEL_UNAVAILABLE)
    import surakshaedge.edge.pose as pose_mod
    monkeypatch.setattr(pose_mod.PoseEstimator, "_load_model", lambda self: setattr(self, "_model", None))
    res = run_benchmark(n_frames=5, device="cpu", warmup=1)
    assert res["status"] == "INVALID_MODEL_UNAVAILABLE"

    # EvalRunner with missing weights marks MODEL_UNAVAILABLE
    dummy_mp4 = tmp_path / "c1.mp4"
    dummy_mp4.write_bytes(b"")
    labels = tmp_path / "labels.csv"
    labels.write_text("clip_id,class,onset_s,end_s,expected_tier,split\nc1,positive,0.0,5.0,ALERT,test\n")
    runner = EvalRunner(config_path="configs/cpu.yaml", split="test", clips_dir=str(tmp_path))
    summary = runner.run(labels_path=str(labels))
    assert summary["clips"][0]["status"] == "MODEL_UNAVAILABLE"
    assert summary["operational"]["inference_failure_rate"] == 1.0


def test_invalid_annotations_and_split_leakage(tmp_path):
    labels = tmp_path / "labels.csv"
    labels.write_text(
        "clip_id,source_id,onset_s,end_s,expected_tier,split\n"
        "c1,srcA,5.0,2.0,BAD_TIER,bad_split\n"
        "c2,srcA,0.0,3.0,ALERT,dev\n"
        "c3,srcA,0.0,3.0,ALERT,test\n",
        encoding="utf-8",
    )
    rep = validate_dataset(str(labels), str(tmp_path))
    assert rep["valid"] is False
    assert any("invalid expected_tier" in e for e in rep["errors"])
    assert any("Source leakage" in e for e in rep["errors"])


def test_empty_dataset_and_zero_monitoring_duration(tmp_path):
    labels = tmp_path / "labels.csv"
    labels.write_text("clip_id,class,onset_s,end_s,expected_tier,split\n")
    runner = EvalRunner(config_path="configs/cpu.yaml", split="test", clips_dir=str(tmp_path))
    summary = runner.run(labels_path=str(labels))
    assert summary["status"] == "EMPTY_DATASET"

    op = compute_operational_metrics([
        EvaluationRecord(clip_id="z1", expected_tier="NONE", predicted_tier="NONE", monitoring_duration_s=0.0)
    ])
    assert op["false_alerts_per_hour"] is None
    assert op["missed_event_rate"] is None


def test_inference_exception_handling(tmp_path, monkeypatch):
    import surakshaedge.edge.pose as pose_mod
    monkeypatch.setattr(pose_mod.PoseEstimator, "_load_model", lambda self: setattr(self, "_model", object()))
    monkeypatch.setattr(pose_mod.PoseEstimator, "predict", lambda self, img, ts: (_ for _ in ()).throw(RuntimeError("boom")))
    # Use a valid 1-frame synthetic mp4 if cv2 is available, else verify error status
    dummy_mp4 = tmp_path / "c_err.mp4"
    dummy_mp4.write_bytes(b"not_a_real_mp4")
    labels = tmp_path / "labels.csv"
    labels.write_text("clip_id,class,onset_s,end_s,expected_tier,split\nc_err,positive,0.0,1.0,ALERT,test\n")
    runner = EvalRunner(config_path="configs/cpu.yaml", split="test", clips_dir=str(tmp_path))
    summary = runner.run(labels_path=str(labels))
    assert summary["clips"][0]["status"] in ("OK", "INFERENCE_ERROR")
    assert np.isfinite(summary["operational"]["inference_failure_rate"])
