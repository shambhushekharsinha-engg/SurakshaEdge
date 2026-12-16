# Annotation Review Workflow

Implemented in `eval/annotation_workflow.py`.

## Independent Modality Labelling
- **Visual Evidence**: `fall_or_collapse`, `physical_struggle`, `unusual_movement`, `normal_movement`, `sports_exercise`, `dancing_celebration`, `crowd_interaction`, `uncertain_visual`
- **Audio Evidence**: `scream_or_distress`, `shouting`, `cheering`, `speech`, `environmental_noise`, `music`, `silence`, `uncertain_audio`
- **Incident Tier**: `ALERT`, `ADVISORY`, `NONE`, `UNCERTAIN`

Cross-modal inference is prohibited: a fall does not imply a scream, and loud audio does not imply an emergency.

## Reviewer Rules
- Any `UNCERTAIN` label requires a non-empty `uncertainty_reason`.
- Critical categories (`falls_collapse`, `safe_staged_distress`) require 2 independent annotators.
- Any disagreement creates a `DisagreementRecord` (`UNRESOLVED`) and blocks completion until explicitly resolved via `resolve_disagreement()`.
