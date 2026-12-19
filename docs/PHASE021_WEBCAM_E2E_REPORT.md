# Phase 0.21: Webcam E2E Report
- Video-only live MJPEG stream (`GET /api/webcam/stream`) wired to **Webcam** modal in `dashboard/index.html`.
- `audio_available: false` (never claims multimodal monitoring without microphone).
- Duplicate session prevented with HTTP `409 Conflict`.
