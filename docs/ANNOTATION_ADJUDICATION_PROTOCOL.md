# Annotation Adjudication Protocol

Implemented in `eval/annotation_workflow.py`.

- **Independence**: Two distinct `annotator_id` values are required; duplicate submissions by the same annotator are rejected.
- **Completeness**: Visual, audio, and incident labels are validated independently. `UNCERTAIN` requires a non-empty `uncertainty_reason`.
- **Critical Categories**: `falls_collapse` and `safe_staged_distress` require 2 independent reviewers by default (`critical_categories` is configurable on `ClipAnnotationBundle`).
- **Disagreement & Adjudication**: Disagreements create a `DisagreementRecord` (`UNRESOLVED`) preserving both original annotations and blocking completion until an authorized reviewer calls `resolve_disagreement()`.
- **Corrections**: `apply_correction()` preserves prior versions, logs reason/reviewer, and sets `requires_new_freeze = True`.
