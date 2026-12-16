# SurakshaEdge — Dataset Annotation Specification

## Schema (`eval/labels.csv`)
Each row supports:
- `clip_id`: Unique clip identifier (e.g. `POS_S01_gate_T01`).
- `source_id`: Source recording/session ID used to prevent train/val/test leakage.
- `split`: `dev`, `validation`, or `test`.
- `expected_tier`: `ALERT`, `ADVISORY`, `NONE`, or `UNCERTAIN`.
- `class`: `positive`, `hard_negative`, `vision_only`, `audio_only`.
- `onset_s` / `event_start`, `end_s` / `event_end`: Incident window in seconds (`0 <= start <= end`).
- `notes`: Optional annotator notes.

## Modality Independence
- A visual fall or struggle does **not** automatically imply a scream (`vision_only` -> `ADVISORY`).
- Loud audio alone does **not** automatically imply an assault (`audio_only` -> `ADVISORY`).
- Only corroborated visual + audio distress within `1.5 s` maps to `ALERT`.
