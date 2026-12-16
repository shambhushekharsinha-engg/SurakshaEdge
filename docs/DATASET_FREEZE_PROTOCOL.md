# Dataset Freeze Protocol

Implemented via `freeze_dataset()` in `eval/acquisition.py` using `eval/split_dataset.py:assign_splits()`.

## Requirements
- Minimum `75` approved eligible clips (`MIN_PILOT_CLIPS = 75`). Below 75, `freeze_dataset()` returns `status: "BLOCKED"`.
- Deterministic source-grouped `70/15/15` train/validation/test split (`seed=42`).
- Records `dataset_version`, `freeze_timestamp`, `manifest_sha256`, `annotation_version`, `validator_version`, and `code_commit_sha`.
- Test split is locked (`test_split_locked: True`) and must never be used for threshold tuning.
