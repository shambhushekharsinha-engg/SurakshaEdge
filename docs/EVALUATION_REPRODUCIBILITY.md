# Evaluation Reproducibility

Implemented in `eval/phase07_evaluation.py` (`build_reproducibility_metadata()`).

- Records `evaluation_run_id`, `dataset_version`, `manifest_sha256`, `freeze_sha256`, `code_commit_sha`, `evaluation_timestamp`, `mode`, `split_name`, `model_available`, `audio_mode`, `python_version`, `platform`, and `metric_definitions_version`.
- Excludes all PII and private media paths.
