# SurakshaEdge — Final Meeting Demo Script

Use this concise walkthrough to demonstrate only implemented, verified behavior.

## 1. Verify Storage Architecture & Privacy (30s)

1. Open `GET /api/mission-control/storage-audit` and show the live filesystem scan (actual paths, counts, sizes, SQLite counts, disk capacity).
2. Open `GET /api/mission-control/storage-audit/export` and point out:
   - `contains_raw_footage: false`
   - `contains_credentials: false`

## 2. Check Live Webcam Status (20s)

1. Call `GET /api/webcam/status` before starting a stream:
   - `active: false`
   - `privacy_mode: "VOLATILE_RAM_ONLY"`
   - `raw_footage_persisted: false`

## 3. Run Live Webcam Stream & Duplicate Guard (60s)

1. Open `GET /api/webcam/stream?camera=0` to display the MJPEG stream with live `SurakshaEdge | <TIER> | K=<score>` overlay (requires local `cv2`/`ultralytics`/`torch`).
2. Call `GET /api/webcam/status` again to confirm `active: true`, `active_camera_index: 0`, and incrementing `frames_processed`.
3. Attempt a second concurrent `GET /api/webcam/stream?camera=0` and show the HTTP `409 Conflict` duplicate-session guard.

## 4. Single-Frame Analysis API (Optional, 30s)

1. Send a base64 JPEG payload to `POST /api/webcam/analyze-frame` with `{frame_b64, audio_score, camera_id}`.
2. Show the returned `tier`, `k_score`, `s_score`, `persons_detected`, `latency_ms`, `timestamp_utc`, `audio_available`, and `privacy_note: "volatile_ram_only"`.
