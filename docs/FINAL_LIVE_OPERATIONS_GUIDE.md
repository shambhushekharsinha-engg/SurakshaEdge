# SurakshaEdge — Final Live Operations Guide

This guide documents the actually implemented endpoints, scripts, and runtime behavior on branch `feature/final-live-operations-upgrade`.

## 1. Local Server & Dashboard

- FastAPI entry point: `api/main.py`
- Mission Control router: `api/mission_control.py`
- Webcam router: `api/webcam.py`
- Dashboard UI: `dashboard/index.html`

## 2. Live Webcam Operations

### Endpoints (`api/webcam.py`)

| Method & Path | Purpose |
|---|---|
| `GET /api/webcam/status` | Reports real stream state (`active`, `active_camera_index`), `privacy_mode: "VOLATILE_RAM_ONLY"`, `raw_footage_persisted: false`, and last measured frame statistics (`frames_processed`, `last_tier`, `last_k_score`, `last_s_score`, `last_latency_ms`, `last_timestamp_utc`, `audio_available`). |
| `POST /api/webcam/analyze-frame` | Accepts JSON `{frame_b64, audio_score, camera_id}`, decodes the base64 JPEG in volatile RAM, runs `PoseEstimator`, `KinematicsEngine`, and `FusionGate`, updates live stats, and returns tier, scores, person count, latency, and timestamp. Returns HTTP `501` if local `cv2`/`ultralytics`/`torch` dependencies are unavailable, and HTTP `400` on invalid image payloads. |
| `GET /api/webcam/stream?camera=0` | Streams local OpenCV webcam as `multipart/x-mixed-replace; boundary=frame` MJPEG with live pose, kinematics, and fusion overlay. Returns HTTP `409` if a webcam stream is already active on any camera index, and HTTP `501` if local inference dependencies are unavailable. |

### Duplicate-Session Guard

`_stream_lock` and `_active_stream_camera` in `api/webcam.py` prevent multiple concurrent `/api/webcam/stream` sessions on the same host. When a session ends or fails to open, the `finally` block releases the OpenCV capture handle and clears `_active_stream_camera`.

### Standalone Script

- `scripts/run_webcam.py` — local webcam runner.

## 3. Storage Audit & Mission Control

- `GET /api/mission-control/storage-audit` — live filesystem scan returning actual paths, file counts, byte sizes, SQLite record counts, and disk capacity.
- `GET /api/mission-control/storage-audit/export` — sanitized JSON audit export (`contains_raw_footage: false`, `contains_credentials: false`).
