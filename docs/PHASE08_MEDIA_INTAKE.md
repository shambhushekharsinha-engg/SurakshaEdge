# Phase 0.8 Media Intake

Implemented in `eval/media_intake.py` (`intake_local_media()`).

- Computes SHA-256 checksums, inspects video/audio streams and duration via `inspect_media_file()`.
- Flags corrupted or unsupported-format files.
- Always initializes new records as `PENDING_REVIEW` (never auto-approves).
- Excludes absolute personal directory paths from sanitized outputs.
