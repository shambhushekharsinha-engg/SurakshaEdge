# Phase 0.15: Webcam Operator Guide

1. Start locally: `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000`
2. Open `http://localhost:8000` in Chrome or Edge.
3. Click **Webcam** -> **Start Webcam** (uses local OpenCV MJPEG stream `/api/webcam/stream`).
4. Check `GET /api/webcam/status` for real-time `frames_processed`, `last_tier`, `last_k_score`, `last_latency_ms`.
5. Click **Stop** to release the camera immediately.
