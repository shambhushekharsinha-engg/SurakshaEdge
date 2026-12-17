# SurakshaEdge — Evaluation Protocol (Phase 0.1)

## 1. Workflow
1. Validate dataset integrity first:
   ```bash
   python eval/validate_dataset.py --labels eval/labels.csv --clips-dir data/clips
   ```
2. Run modality or multimodal evaluation:
   ```bash
   python eval/run_eval.py --split validation --config configs/cpu.yaml --modality multimodal --out results/eval_val.json
   ```
   Supported `--modality` values: `multimodal`, `vision`, `audio`, `fusion`.

## 2. Operational Tiers & Event Matching
- **Supported tiers:** `ALERT`, `ADVISORY`, `NONE`, `UNCERTAIN`.
- `UNCERTAIN` samples are excluded from positive/negative confusion-matrix denominators and reported separately.
- **Event-level matching:** Each clip is evaluated at the event level using deterministic video-clock timestamps (`frame_count / fps`). Frame-level correlation is never counted as independent incidents.
- **Duplicate suppression:** `FusionGate` enforces a `10.0 s` cooldown per zone with `+0.15` escalation override.

## 3. Metric Definitions
- **Classification:** Per-tier `precision`, `recall`, `F1`, `macro_f1`, `weighted_f1`, and 3×3 confusion matrix (`ALERT`, `ADVISORY`, `NONE`). Zero denominators return `None` (`NA`), never `0.0`.
- **Operational:** `false_alerts_per_hour = false_alerts / (monitoring_duration_s / 3600)`, `missed_event_rate`, `detection_latency_s` (`p50`, `p95`), `missing_data_rate`, `inference_failure_rate`.
- **Performance:** `model_inference`, `video_decode`, and `end_to_end_frame` latencies (`p50`, `p95`, `p99`, `mean`).

## 4. Benchmark Validity Rules
- `eval/benchmark.py` runs synthetic random-tensor smoke tests (`input_type: "synthetic_smoke"`) and **must never** be reported as real-world accuracy.
- Missing model weights (`pose._model is None`) produce `INVALID_MODEL_UNAVAILABLE` and exit non-zero.

## 5. Audio Heuristic Limitation
When `AudioScorer.mode == "energy_fallback"`, `run_eval.py` labels `audio_mode` as `energy_fallback_heuristic`. Loudness heuristics are **not** validated scream detectors.
