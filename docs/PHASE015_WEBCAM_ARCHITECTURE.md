# Phase 0.15: Webcam Architecture

- Backend: `api/webcam.py` (`GET /api/webcam/status`, `POST /api/webcam/analyze-frame`, `GET /api/webcam/stream`)
- Frontend: `dashboard/index.html` **Webcam** modal (`<img src="/api/webcam/stream">`)
- Pipeline: `PoseEstimator.predict(frame, ts_ns)` -> `KinematicsEngine.update(poses, ts_ns)` -> `FusionGate.update(...)`
- Concurrency: `_stream_lock` + `_active_stream_camera` returns HTTP `409` on duplicate session.
- Audio: `audio_available: false` on MJPEG stream (`MISSING_AUDIO` — never inferred from video).
- Privacy: Volatile RAM only; zero continuous disk writes.
