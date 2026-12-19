# Phase 0.16: Upload Architecture
Implemented in `api/video_upload.py` (`POST /api/video/inspect-upload`), reusing `edge/pyav_adapter.py:inspect_media_pyav()`. Uses UUID temp filenames in `TemporaryDirectory` with verified cleanup (`cleanup_verified: true`).
