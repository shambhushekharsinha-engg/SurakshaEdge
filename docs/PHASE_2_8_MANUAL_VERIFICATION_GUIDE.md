# SurakshaEdge Phase 2.8 — Manual Verification Guide

1. Start local FastAPI (`uvicorn api.main:app --host 127.0.0.1 --port 8000`) and ngrok (`ngrok http 8000 --url https://limeade-effective-silver.ngrok-free.dev`).
2. Open the dashboard and inspect `#p28-truth-strip` at the bottom:
   - `API: CONNECTED` with a live timestamp for last health check.
   - `MODEL: MODEL READY` only when weights are loaded (otherwise `MODEL UNAVAILABLE` / `NOT VERIFIED`).
   - `WEBCAM AUDIO: VIDEO-ONLY (audio_available: false)`.
   - `INCIDENT STORE: SQLite local architecture`.
3. Open **Webcam**, grant camera permission, confirm real frame capture & score updates.
4. Test responsive layouts at `1920×1080`, `1366×768`, `1280×720`, `768×1024`, `390×844`, and `360×800`.
5. Stop both `uvicorn` and `ngrok` with `Ctrl+C` after testing.
