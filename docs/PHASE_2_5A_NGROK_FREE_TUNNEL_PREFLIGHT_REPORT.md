# SurakshaEdge Phase 2.5A — ngrok Free Tunnel Integration Preflight Report

> **Final Decision:** `PARTIAL PASS — BLOCKERS REMAIN`
> *(Sanitized ngrok loopback template and offline preflight tests passed cleanly. Live ngrok Free account verification, assigned static domain confirmation, browser interstitial behavior on `fetch()`, and manual AWS EC2 credit check remain pending outside this offline phase.)*

## 1. Git State
- **Branch:** `main` (local commit only — **not pushed**, **no cloud/tunnel operations performed**)
- **Starting SHA:** `294ab8a`
- **Final SHA:** recorded in the commit containing this report
- **EC2:** `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`) — untouched and **`stopped`**.

## 2. Files Added
- `deployment/aws/ngrok.yml.example` — Sanitized ngrok v3 config using `${NGROK_AUTHTOKEN}` and `${NGROK_STATIC_DOMAIN}`, forwarding outbound TLS tunnel traffic to `http://127.0.0.1:8000` (FastAPI loopback only — no public port `8000` needed).
- `tests/unit/test_phase025a_ngrok_preflight.py` — Verifies env-var token placeholder, loopback target, and zero ngrok tokens/bypass headers in frontend files.
- `docs/PHASE_2_5A_NGROK_FREE_TUNNEL_PREFLIGHT_REPORT.md` — This report.

## 3. Target Tunnel Architecture
- `Browser` → HTTPS/WSS → `Vercel (https://surkashaedge.vercel.app/)` → HTTPS/WSS → `ngrok Free Endpoint` → Outbound Tunnel → `ngrok Agent on EC2` → `http://127.0.0.1:8000` (`uvicorn api.main:app --host 127.0.0.1 --port 8000`).
- **Vercel env vars (after account setup):** `API_BASE_URL=https://<your-assigned-ngrok-domain>`, `WS_URL=wss://<your-assigned-ngrok-domain>`.

## 4. Security Review & Token Handling
- Token supplied via `NGROK_AUTHTOKEN` env var only — never committed, never logged, never placed in Vercel/frontend JS.
- Rotate immediately in the ngrok dashboard if compromised.
- FastAPI keeps `CORS_ALLOWED_ORIGINS` allowlist (`https://surkashaedge.vercel.app`) and `SURAKSHA_API_TOKEN` auth intact (HTTP `401` / WS `1008`).
- **ngrok Free Caveat (Manual Verification Required):** Free plan browser interstitial pages can block cross-origin `fetch()` calls unless handled properly; verify exact current ngrok Free bandwidth/request limits and interstitial behavior in official docs (`https://ngrok.com/pricing`, `https://ngrok.com/docs`) before live testing.

## 5. Offline Test Results
- `python -m pytest surakshaedge/tests/unit/test_phase025a_ngrok_preflight.py surakshaedge/tests/unit/test_phase024c_frontend_wiring.py surakshaedge/tests/unit/test_phase024b_frontend_config.py surakshaedge/tests/unit/test_phase023a_cors.py surakshaedge/tests/unit/test_phase023b_supabase_rls_static.py surakshaedge/tests/unit/test_phase024_webcam_security.py -v` → **`18 passed in 0.37s`**
- `python -m ruff check surakshaedge/tests/unit/test_phase025a_ngrok_preflight.py` → **`All checks passed!`**

## 6. Verification Classification
- **Offline verified:** ngrok YAML template, loopback binding design, frontend resolver wiring, CORS/auth unit tests.
- **Requires manual account verification:** ngrok Free assigned dev domain, current monthly bandwidth/request limits, AWS credit balance.
- **Requires future live testing:** Actual HTTPS/WSS round-trip from `https://surkashaedge.vercel.app/` through ngrok to EC2 FastAPI.
