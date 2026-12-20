# SurakshaEdge Phase 2.5B — ngrok Free Domain & Browser Interstitial Compatibility Report

> **Final Decision:** `PASS — FREE PLAN COMPATIBILITY READY`

## 1. Git State
- **Branch:** `main` (local commit only — **not pushed**, **EC2 untouched & stopped**)
- **Starting SHA:** `9f69e89`
- **Final SHA:** recorded in the commit containing this report

## 2. Changes Made
- `deployment/aws/ngrok.yml.example` — Renamed `NGROK_STATIC_DOMAIN` → `NGROK_DEV_DOMAIN` to clearly distinguish an automatically assigned Free development domain (obtained from your ngrok dashboard) from a reserved/custom static domain. Verified v3 schema (`version: "3"`, `agent.authtoken`, `endpoints[].url`, `endpoints[].upstream.url`).
- `dashboard/index.html` — Added `ngrok-skip-browser-warning: "true"` **centrally** inside `apiFetch()` only when the target URL contains `ngrok`. Preserves all existing `Authorization` / `Content-Type` headers. **Not** added to WebSocket handshakes or unrelated external URLs. *(Note: this header bypasses the browser interstitial only — it does not authenticate or secure the API.)*
- `api/main.py` — Added `"ngrok-skip-browser-warning"` to `CORSMiddleware` explicit `allow_headers`.
- `tests/unit/test_phase025a_ngrok_preflight.py` — Updated to allow the intentional central interstitial header while keeping the zero-`NGROK_AUTHTOKEN` assertion.
- `tests/unit/test_phase025b_ngrok_compat.py` — Tests `NGROK_DEV_DOMAIN`, single central header injection, and real FastAPI `OPTIONS` preflight allowing both `Authorization` and `ngrok-skip-browser-warning`.

## 3. Test Results
- `python -m pytest` (Phase 2.5B, 2.5A, 2.4C, 2.4B, 2.3A, 2.3B, webcam security) → **`21 passed, 1 warning in 0.65s`**
- `python -m ruff check surakshaedge/api/main.py surakshaedge/tests/unit/test_phase025a_ngrok_preflight.py surakshaedge/tests/unit/test_phase025b_ngrok_compat.py` → **`All checks passed!`**
