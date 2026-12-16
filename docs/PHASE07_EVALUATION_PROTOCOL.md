# Phase 0.7 Evaluation Protocol

Implemented in `eval/phase07_evaluation.py`.

- **Path A (Real-World Baseline)**: Permitted only when >= 75 approved, permission-verified, annotation-complete clips exist in a valid frozen dataset with locked test split and available models.
- **Path B (Evaluation Readiness)**: Selected when approved data is `< 75` or any gate fails. Produces sanitized `NOT_RUN` / `BLOCKED` reports with `null` metrics.
