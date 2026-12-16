# Dataset Quality Assurance

Implemented in `eval/dataset_quality.py` (`analyze_dataset_quality()`).

- Reports raw counts and percentages across all 7 pilot categories (100-clip target, 75-clip minimum usable threshold).
- Tracks modality coverage (`video_only`, `audio_only`, `both_modalities`, `neither_modality`), label distributions, `UNCERTAIN` frequency, unresolved disagreements, and source-group concentration.
- Emits explicit warnings for empty/underrepresented categories, source concentration (>30%), label imbalance, and unresolved disagreements without silently excluding difficult records.
- Limitation: numerical balance does not guarantee real-world representativeness.
