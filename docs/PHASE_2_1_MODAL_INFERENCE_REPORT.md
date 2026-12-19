# SurakshaEdge Phase 2.1 — Modal Cloud Inference Report

> **Final Decision:** `PARTIAL PASS — CLOUD FOUNDATION READY`
> *(Deployment foundation is created locally, but live Modal cloud deployment, billing cap verification, and cloud CPU/GPU benchmarks could not be executed in the offline sandbox where `modal` is not installed and no Modal account is linked.)*

## 1. Git Baseline & SHA
- **Branch:** `main` (local only, not pushed to `origin`)
- **Starting SHA:** `2086458` (descendant of `bd29e9b`)
- **Final SHA:** recorded in the commit containing this report
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, all `results/ur_fall_*.json`, and all model weights).

## 2. Exact Files Added
- `deployment/modal/modal_app.py` — Modal ASGI wrapper around existing `api.main:app`, CPU-first default, `min_containers=0`, `max_containers=1`, explicit `/api/cloud/readiness` states (`SERVICE_STARTING`, `SERVICE_READY`, `MODEL_LOADING`, `MODEL_READY`, `MODEL_UNAVAILABLE`, `INFERENCE_BUDGET_EXHAUSTED`, `SESSION_ACTIVE`, `SESSION_DISCONNECTED`).
- `deployment/modal/requirements.txt` — Cloud inference dependencies (separate from root `requirements.txt`).
- `deployment/modal/.modalignore` — Excludes datasets, DBs, secrets, and experimental pilot ONNX models.
- `deployment/modal/README.md` — Setup, zero-spend checklist, and teardown commands.
- `docs/PHASE_2_1_MODAL_INFERENCE_REPORT.md` — This report.

## 3. Model Compatibility Results
- `models/yolov8n-pose.pt` (`6,832,633 bytes`, ~6.5 MB) — present and included in Modal image.
- `models/audio_cnn.onnx` (`113,075 bytes`, ~110 KB) — present and included in Modal image.
- Experimental pilot models (`audio_cnn_mivia_real.onnx`, `audio_cnn_retrained_pilot.onnx`) — excluded from cloud image via `.modalignore`.
- Live webcam path remains **video-only** (`audio_available: false`); `SinglePersonFallDetector` (`edge/fall_detector.py`) is **not** wired into live webcam processing.

## 4. CPU Benchmark Results (Cloud Container)
- **Status:** `NOT_EXECUTED` (offline sandbox; `modal` SDK not installed and no Modal account configured).

## 5. Optional GPU Benchmark Results
- **Status:** `NOT_EXECUTED` (GPU disabled by default; requires explicit user authorization and verified zero-spend boundary).

## 6. WebSocket Session Test Results
- Existing `api/auth_guard.py` (`verify_websocket_token`) and `api/main.py` WebSocket routes (`/ws/alerts`, `/stream/status`) are reused as-is via Modal ASGI.
- Live cloud WebSocket round-trip test: `NOT_EXECUTED` (requires live Modal endpoint).

## 7. Startup & Model Loading Times
- **Status:** `NOT_EXECUTED` (no cloud container deployed).

## 8. Memory & Latency Measurements
- **Status:** `NOT_EXECUTED` (no cloud container deployed).

## 9. Free-Credit Consumption
- **Actual Consumption:** `$0.00` (no Modal resources created or started).

## 10. Verified Zero-Spend Safeguards
- No deployment was executed because Modal Starter billing/overage controls could not be verified inside the offline sandbox.
- `deployment/modal/modal_app.py` enforces `MODAL_GPU=none` (CPU default), `min_containers=0`, `max_containers=1`, `scaledown_window=60`, and a `MODAL_BUDGET_EXHAUSTED=1` fail-closed kill switch returning HTTP `503` / `INFERENCE_BUDGET_EXHAUSTED`.

## 11. Remaining Blockers
1. `modal` Python SDK is not installed in the local environment.
2. Modal Starter account billing / hard no-charge limit must be verified manually before any `modal serve` or `modal deploy`.
3. Cloud CPU/GPU latency, memory, cold-start, and WebSocket round-trip benchmarks must be executed on a live Modal container.

## 12. Recommended Compute Configuration
- Start with **CPU-only** (`cpu=2.0`, `memory=2048`, `min_containers=0`, `max_containers=1`) for the first live benchmark.
- Only evaluate GPU (`T4`/`L4`) if CPU FPS/p95 latency fails the real-time target **and** after confirming hard credit-cap protection.
