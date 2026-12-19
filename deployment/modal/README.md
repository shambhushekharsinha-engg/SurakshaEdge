# SurakshaEdge — Modal Cloud Inference (Phase 2.1)

This package wraps the existing SurakshaEdge FastAPI application (`api/main.py`) for deployment on **Modal Starter** with strict zero-spend defaults.

## Zero-Spend Safeguards (Required Before Any Deploy)
1. Confirm your Modal workspace is on the **Starter** plan with the $30/month included credit and **no payment method / hard spend cap configured** so overages cannot occur.
2. Keep `MODAL_GPU=none` (CPU default) and `min_containers=0`, `max_containers=1`.
3. Never run unattended GPU loops or leave dev servers running after testing.
4. Set `MODAL_BUDGET_EXHAUSTED=1` if credits are depleted so `/api/cloud/readiness` returns HTTP 503 with `INFERENCE_BUDGET_EXHAUSTED`.

## Current Honest Limitations
- **Video-only live webcam:** `audio_available` is `false` on the live webcam path.
- **Offline fall detector:** `edge/fall_detector.py` (`SinglePersonFallDetector`) is **not** wired into live webcam processing.
- **Models:** Uses `models/yolov8n-pose.pt` (~6.5 MB) and `models/audio_cnn.onnx` (~110 KB). Experimental pilot ONNX models are excluded via `.modalignore`.

## Commands (Run Outside Offline Sandbox)
```powershell
pip install modal
modal setup
modal serve deployment/modal/modal_app.py   # Temporary dev endpoint (auto-stops on Ctrl+C)
modal app stop surakshaedge-inference       # Ensure zero running containers
```
