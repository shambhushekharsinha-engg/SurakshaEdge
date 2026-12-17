# SurakshaEdge — Dataset Annotation Specification (Phase 0.2)

## Independent Modality Rules
1. **Video and audio must be annotated independently** before assigning `expected_tier`.
2. A fall or struggle does **not** automatically imply a scream.
3. Loud music, cheering, or shouting is **not** automatically distress.
4. Separate observable evidence from assumptions about intent.
5. Annotators must mark ambiguous events as `UNCERTAIN` with `uncertainty_reason`.
6. Critical clips should receive independent review by two annotators; disagreements are logged and resolved in review.
7. **Never** generate ground-truth annotations from model predictions.

## Schemas
- **Video:** `clip_id`, `event_id`, `visual_event`, `event_start`, `event_end`, `person_count`, `posture`, `movement`, `occlusion`, `lighting`, `camera_view`, `ground_truth`, `annotator_id`, `review_status`.
- **Audio:** `clip_id`, `event_id`, `audio_event`, `start_time`, `end_time`, `background_noise`, `speaker_count`, `audio_quality`, `ground_truth`, `annotator_id`, `review_status`.
- **Incident:** `clip_id`, `visual_evidence`, `audio_evidence`, `incident_type`, `expected_tier` (`ALERT`, `ADVISORY`, `NONE`, `UNCERTAIN`), `confidence`, `uncertainty_reason`, `notes`.
