# Phase 0.26 Physical Webcam Acceptance Procedure

**Status**: `BLOCKED_HARDWARE_UNAVAILABLE` (no physical camera accessible in automated test environment).

## Manual Operator Steps
1. Start local server: `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000`
2. Open `http://localhost:8000` in Chrome/Edge.
3. Click **Webcam** -> **Start Webcam** (verify live video feed from `/api/webcam/stream`).
4. Check `GET /api/webcam/status` for `frames_processed`, `last_tier`, `last_k_score`, `last_latency_ms`.
5. Stop monitoring and verify camera release and zero raw video persisted on disk.
