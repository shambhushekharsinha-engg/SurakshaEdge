# Phase 0.24: Webcam Implementation
- `GET /api/webcam/status`: Exposes `active`, `active_camera_index`, `avg_latency_ms`, `p50_latency_ms`, `p95_latency_ms`, `privacy_mode`, and `stats`.
- `POST /api/webcam/analyze-frame`: Protected by `verify_deployment_token`; runs `PoseEstimator.predict` -> `KinematicsEngine.update` -> `FusionGate.update`.
- `GET /api/webcam/stream`: Live OpenCV MJPEG stream with HTTP `409` duplicate-session guard (video-only, `audio_available: false`).
