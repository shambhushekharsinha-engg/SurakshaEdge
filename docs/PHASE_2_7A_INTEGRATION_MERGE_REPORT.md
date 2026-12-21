# SurakshaEdge Phase 2.7A — Integration, Merge & Full Regression Report

> **Final Decision:** `PARTIAL PASS — INTEGRATION COMPLETE WITH DOCUMENTED LIMITATIONS`
> *(All Phase 2.3A–2.6B and live ngrok wiring commits are already consolidated on `main` @ `9c0adc4` and synced with `origin/main`. Automated deployment, CORS, auth, RLS-static, and webcam security regression tests all passed cleanly. Physical webcam capture, live incident persistence to Supabase, and live audio/fall-detector integration remain documented limitations.)*

## 1. Git Baseline & Consolidation Status
- **Branch:** `main` (synced with `origin/main`)
- **Starting SHA:** `9c0adc4` (no additional merge required — all prior phases already reachable from `main`):
  - `9c0adc4` — `chore(vercel): configure live ngrok Free HTTPS/WSS dev endpoint`
  - `8211899` — `docs(phase2.6b): add hybrid deployment readiness audit`
  - `3207948` — `feat(phase2.6a): add sanitized hybrid deployment templates and tests`
  - `4ba795f` — `fix(phase2.5c): enforce strict ngrok hostname validation in apiFetch`
  - `15c7b08` — `feat(phase2.5b): add ngrok Free dev domain naming and interstitial header with CORS preflight test`
  - `9f69e89` — `docs(phase2.5a): add sanitized ngrok loopback config, tests, and preflight report`
  - `294ab8a` — `feat(phase2.4c): wire all frontend fetch and WebSocket calls to SURAKSHA_CONFIG`
  - `b2b448e` — `feat(phase2.4b): add SURAKSHA_CONFIG resolvers, load config.js, and tests`
  - `8fa53eb` — `docs(phase2.4a): add Vercel to AWS EC2 integration preflight report`
  - `aa5d2f0` — `style(mobile): add 56px bottom clearance above tab bar for #map-wrap`
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, `results/ur_fall_*.json`, all model weights).

## 2. Regression & Lint Results
- `python -m pytest` (Phases 2.6A, 2.5C, 2.5B, 2.5A, 2.4C, 2.4B, 2.3A, 2.3B, webcam security) → **`26 passed, 1 warning in 0.63s`**
- `python -m ruff check` (API & Phase 2.3A–2.6A tests) → **`All checks passed!`**

## 3. Live Incident Pipeline & Honest Limitations Audit
- **Authoritative Persistence:** **SQLite** (`data/mission_control_incidents.db`) is currently active locally. Supabase PostgreSQL (`SurakshaEdge-Staging`, `wagrjftiwtegoukvfyud`) has fail-closed RLS tables and the private `suraksha-evidence` bucket created, but backend dual-write/switchover is not yet active.
- **Webcam & Modality Limitations:**
  - Live webcam path remains **video-only** (`audio_available: false`); loudness fallback is not trained scream detection.
  - `SinglePersonFallDetector` (`edge/fall_detector.py`) is **not** wired into the live webcam loop.
  - Missing model weights fail closed as `MODEL_UNAVAILABLE`.
- **Cloud Compute:** AWS EC2 `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`) remains **`stopped`**.

## 4. Repeatable Live Connectivity Test Plan
Frontend: `https://surkashaedge.vercel.app/` · Tunnel: `https://limeade-effective-silver.ngrok-free.dev` · Backend: `127.0.0.1:8000`.
1. Verify `GET /health`, `/events`, `/cameras`, `/zones` return `200 OK` (already confirmed live in browser).
2. Verify `WS /ws/alerts` shows green `LIVE` / `WS Connected` / `WS: OK`.
3. Verify zero CORS / ngrok interstitial / JS console errors.
4. Manually test physical webcam capture, live score updates, incident generation, persistence, and browser refresh reconnect.
5. Shut down local `uvicorn` + `ngrok` cleanly when done.
