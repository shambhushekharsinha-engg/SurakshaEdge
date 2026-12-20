# SurakshaEdge Phase 2.4B — Frontend Runtime API & WebSocket Configuration Report

> **Final Decision:** `PARTIAL PASS — BLOCKERS REMAIN`
> *(Central runtime config module, `<script src="/config.js"></script>` load, HTTPS/WSS validation, `BACKEND_NOT_CONFIGURED` state, and offline tests are complete and passing. Full replacement of the 14 individual `fetch()` sites and 1 `new WebSocket()` site in `dashboard/index.html` to call `SURAKSHA_CONFIG.resolveApiUrl`/`resolveWsUrl`, plus EC2 TLS termination and manual AWS credit check, remain as next steps before live Vercel → EC2 connectivity.)*

## 1. Git State
- **Branch:** `main` (local commit only — **not pushed**, **not deployed**)
- **Starting SHA:** `8fa53eb`
- **Final SHA:** recorded in the commit containing this report
- **Protected files:** Untouched.

## 2. Network Calls Audited in `dashboard/index.html`
- **14 `fetch()` calls:** `/inspect-url` (L2947), `/cameras` (L3456), `/zones` (L3501), `/events/${id}/feedback` (L3777), `/simulate` (L3805), `/events` (L3961), `/health` (L3971, L4196), `/api/webcam/analyze-frame` (L4494), `/api/mission-control/readiness` (L4572), `/api/mission-control/storage-audit` (L4573), `/api/mission-control/incidents` (L4574), `/api/video/inspect-upload` (L4587), `/api/video/validate-url` (L4593).
- **1 `WebSocket` constructor:** `new WebSocket(url)` (L3906).
- **`EventSource`:** None.

## 3. Files Modified / Added
- `dashboard/config.js` — Added `resolveApiUrl()`, `resolveWsUrl()`, `CONNECTION_STATE` (`LOCAL_DEFAULT`, `CONFIGURED`, `BACKEND_NOT_CONFIGURED`, `INVALID_CONFIG`), trailing-slash normalization, HTTPS/WSS enforcement on HTTPS pages, and zero localhost fallback on deployed hosts.
- `dashboard/index.html` — Added `<script src="/config.js"></script>` in `<head>`.
- `tests/unit/test_phase024b_frontend_config.py` — Static tests for config contract, HTTPS/WSS enforcement, and `<script src="/config.js">`.
- `docs/PHASE_2_4B_FRONTEND_RUNTIME_CONFIG_REPORT.md` — This report.

## 4. Test Commands & Results
- `python -m pytest surakshaedge/tests/unit/test_phase024b_frontend_config.py surakshaedge/tests/unit/test_phase023a_cors.py surakshaedge/tests/unit/test_phase023b_supabase_rls_static.py surakshaedge/tests/unit/test_phase024_webcam_security.py -v` → **`12 passed in 0.38s`**
- `python -m ruff check surakshaedge/tests/unit/test_phase024b_frontend_config.py` → **`All checks passed!`**

## 5. Remaining Blockers
1. Wire the 14 `fetch()` calls and 1 `new WebSocket()` site inside `dashboard/index.html` to use `window.SURAKSHA_CONFIG.resolveApiUrl()` / `resolveWsUrl()` with honest `BACKEND_NOT_CONFIGURED` / `DISCONNECTED` UI handling.
2. Configure HTTPS/WSS TLS termination (port `443`) in front of EC2 (`i-018a02fe7ba3cfa0c`, currently `stopped`).
3. Verify remaining AWS credit balance manually before starting EC2.
