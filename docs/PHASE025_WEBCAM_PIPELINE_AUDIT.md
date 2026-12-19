# Phase 0.25 — Webcam Pipeline Audit

- **Starting branch:** `feature/phase024-live-webcam-inference` (`15f56db`)
- **Working branch:** `feature/phase025-physical-webcam-acceptance`
- **Protected main:** `e3c86a5`

## Findings

1. **Silent `k_t` vs `K_t` attribute mismatch (FIXED in `api/webcam.py`)**
   - `edge/kinematics.py` defines `KScore.K_t` (capital `K`).
   - `api/webcam.py` read `getattr(k_res, "k_t", 0.0)` in both `analyze_webcam_frame` and `stream_local_webcam`, causing `k_score` to always evaluate to `0.0`.
   - **Note (out of scope, unfixed):** `api/video_upload.py:86` has the same `getattr(k_res, "k_t", 0.0)` defect.

2. **Per-frame pipeline re-instantiation (FIXED in `api/webcam.py`)**
   - `analyze_webcam_frame` previously created fresh `PoseEstimator()`, `KinematicsEngine()`, and `FusionGate()` instances on every HTTP request, reloading weights and wiping temporal state.
   - Replaced with thread-safe cached `_cached_pose` and per-`camera_id` `(KinematicsEngine, FusionGate)` pipelines defaulting to `models/yolov8n-pose.pt`.

3. **Silent `MODEL_UNAVAILABLE` (FIXED in `edge/pose.py` & `api/webcam.py`)**
   - `PoseEstimator` previously returned `[]` silently when `_model` failed to load.
   - Added `PoseEstimator.is_available` property. `api/webcam.py` now returns `status="MODEL_UNAVAILABLE"`, `tier="MODEL_UNAVAILABLE"`, `model_available=False`, `k_score=None`, `incident_id=None` instead of reporting a safe `NONE`.

4. **Missing incident persistence (FIXED in `api/webcam.py`)**
   - Real `ALERT` and `ADVISORY` decisions now persist to `api.mission_control._default_store` with `is_simulated=False` and `category="live_webcam_detection"`.

5. **Frontend only opened MJPEG stream (FIXED in `dashboard/index.html`)**
   - `startWebcam()` previously only pointed `<img id="webcam-mjpeg">` at `/api/webcam/stream`.
   - Updated to capture frames via `navigator.mediaDevices.getUserMedia`, encode to JPEG on `<canvas>`, POST to `/api/webcam/analyze-frame`, and render live `tier`, `K_t`, `persons_detected`, `latency_ms`, `MODEL_UNAVAILABLE`, and `incident_id`.

6. **Camera open failure returned empty HTTP 200 stream (FIXED in `api/webcam.py`)**
   - `stream_local_webcam` now validates `cap.isOpened()` before returning `StreamingResponse`, releases the capture, resets `_active_stream_camera = None`, and returns HTTP `503`.
