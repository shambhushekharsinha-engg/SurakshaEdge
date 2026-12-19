# Phase 0.18: Privacy Audit
- No raw video frames persisted to disk during webcam streaming (`GET /api/webcam/stream`) or single-frame analysis (`POST /api/webcam/analyze-frame`).
- Uploaded videos use UUID temp files inside `TemporaryDirectory` and are removed upon completion or error.
- Incident database stores only structured JSON metadata and timelines.
