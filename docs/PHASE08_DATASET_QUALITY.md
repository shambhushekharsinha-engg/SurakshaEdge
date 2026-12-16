# Phase 0.8 Dataset Quality & Modality Coverage

Uses `eval/dataset_quality.py` and `eval/media_intake.py:assess_modality_coverage()`.

- Tracks `both`, `video_only`, `audio_only`, and `neither` modality counts.
- Reports per-mode suitability (`vision_only`, `audio_only`, `fusion`, `multimodal`).
- Missing audio or video is never counted as a negative label.
