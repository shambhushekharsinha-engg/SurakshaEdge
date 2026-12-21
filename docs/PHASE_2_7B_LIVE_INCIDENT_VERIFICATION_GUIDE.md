# SurakshaEdge Phase 2.7B — Live Incident Verification Guide (Manual)

Use the existing endpoints:
- **Frontend:** `https://surkashaedge.vercel.app/`
- **Tunnel:** `https://limeade-effective-silver.ngrok-free.dev`
- **Local FastAPI:** `http://127.0.0.1:8000` (EC2 `i-018a02fe7ba3cfa0c` stays **stopped**)

## Step-by-Step Verification
1. **Start local FastAPI:**
   ```powershell
   cd C:\SurakshaEdge\surakshaedge
   $env:CORS_ALLOWED_ORIGINS = "http://localhost:8000,http://127.0.0.1:8000,https://surkashaedge.vercel.app"
   uvicorn api.main:app --host 127.0.0.1 --port 8000
   ```
2. **Start ngrok Free tunnel:**
   ```powershell
   ngrok http 8000 --url https://limeade-effective-silver.ngrok-free.dev
   ```
3. **Open Vercel frontend:** `https://surkashaedge.vercel.app/`.
4. **Confirm REST connectivity:** `/health`, `/events`, `/cameras`, `/zones` return `200 OK`.
5. **Confirm WebSocket connectivity:** Header shows green **`LIVE`** / **`WS Connected`**, footer shows **`WS: OK`**.
6. **Enable physical webcam** and verify live video preview & changing scores (note: **video-only**, `audio_available: false`).
7. **Trigger a controlled safe test event** and verify incident creation + SQLite persistence (`data/mission_control_incidents.db`).
8. **Verify dashboard updates** without a full page reload and confirm no duplicate incidents after refresh.
9. **Test reconnect:** Briefly stop/restart ngrok (`Ctrl+C` then rerun) and confirm the dashboard reconnects cleanly.
10. **Shut down cleanly:** Press `Ctrl+C` in both `uvicorn` and `ngrok` terminals.
