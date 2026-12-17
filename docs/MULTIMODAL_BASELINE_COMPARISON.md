# Multimodal Baseline Comparison

- Evaluates `vision_only`, `audio_only`, `fusion`, and `multimodal` on a documented frozen cohort.
- `audio_only` explicitly distinguishes `trained_mfcc_cnn` from `heuristic_energy_fallback`.
- **Architecture Note**: In the current codebase, `fusion` and `multimodal` evaluate the same temporal coincidence gate (`edge/fusion.py`) when both modalities are supplied.
