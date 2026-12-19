# Phase 0.25 — Inference Evidence

## Pipeline Implementation

Browser webcam (`dashboard/index.html`)
→ `getUserMedia` + `<canvas>` JPEG capture
→ `POST /api/webcam/analyze-frame`
→ base64 decode & `cv2.imdecode` validation (HTTP 400 on invalid payload)
→ cached `PoseEstimator(model_path="models/yolov8n-pose.pt")` with `is_available` check
→ per-camera stateful `KinematicsEngine` (reads `K_t` capital-K attribute)
→ per-camera stateful `FusionGate`
→ risk tier (`ALERT` / `ADVISORY` / `NONE` / `MODEL_UNAVAILABLE`)
→ `IncidentStore.create_incident()` for `ALERT` / `ADVISORY`
→ Mission Control display & JSON response

## Automated Verification (Unit/Integration with Fakes — NOT Physical Camera)

- `test_webcam_frame_to_inference_reads_Kt_capital`: Verified `K_t=0.82` flows from `KinematicsEngine` through `FusionGate` to `ALERT`, returning `incident_id` and persisting to SQLite.
- `test_webcam_model_unavailable_not_safe_none`: Verified unavailable model returns `status="MODEL_UNAVAILABLE"`, `tier="MODEL_UNAVAILABLE"`, `model_available=False`, `k_score=None`, `incident_id=None`.
- `test_webcam_inference_exception_returns_500`: Verified inference exceptions return HTTP `500` and increment `inference_errors` and `frames_dropped`.
- `test_webcam_camera_unavailable_and_cleanup`: Verified closed capture returns HTTP `503` and resets `_active_stream_camera = None`.

**Disclaimer:** Automated tests use controlled stubs to verify contract and error paths; physical camera inference remains **BLOCKED**.
