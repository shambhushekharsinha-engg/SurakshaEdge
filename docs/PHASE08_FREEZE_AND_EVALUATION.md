# Phase 0.8 Freeze & Evaluation

Integrates `eval/freeze_registry.py` and `eval/phase07_evaluation.py` via `run_phase08_pipeline()`.

- Blocks freeze and baseline execution below 75 approved eligible clips.
- Reports `PHASE08_SOFTWARE_PASS_DATA_BLOCKED` when `0` approved real-world clips exist.
