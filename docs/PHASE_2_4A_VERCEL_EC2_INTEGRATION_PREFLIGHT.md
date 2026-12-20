# SurakshaEdge Phase 2.4A — Vercel Frontend to AWS EC2 Backend Integration Preflight

> **Final Decision:** `PARTIAL PASS — BLOCKERS REMAIN`
> *(All offline configuration, CORS, auth, and unit tests passed. Remaining blockers before live Vercel → EC2 connectivity: HTTPS/WSS TLS termination in front of EC2, wiring `dashboard/index.html` API/WS calls to read `window.SURAKSHA_CONFIG`, and verifying the EC2 public DNS/IP and AWS credit balance after manually starting the instance.)*

---

## 1. Git Branch & SHA
- **Branch:** `main` (synced with `origin/main`)
- **HEAD SHA:** `aa5d2f0`
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, `results/ur_fall_*.json`, and all model weights).
- **No pushes, merges, or cloud resource changes performed in this phase.**

## 2. Files Inspected / Changed
- **Inspected:** `dashboard/config.js`, `dashboard/index.html`, `api/main.py`, `api/cors_config.py`, `api/auth_guard.py`, `deployment/aws/*.ps1`, `deployment/aws/README.md`, `tests/unit/test_phase023a_cors.py`, `tests/unit/test_phase023b_supabase_rls_static.py`, `tests/unit/test_phase024_webcam_security.py`.
- **Changed / Added:** `docs/PHASE_2_4A_VERCEL_EC2_INTEGRATION_PREFLIGHT.md` only.

## 3. Backend API & WebSocket Paths
- **HTTP:** `GET /health`, `GET /events`, `GET /cameras`, `GET /zones`, `GET /api/mission-control/readiness`, `GET /api/mission-control/storage-audit`, `GET/POST /api/mission-control/incidents`, `POST /api/mission-control/incidents/{incident_id}/transition`, `POST /api/mission-control/demo/{scenario_id}`, `GET /api/webcam/status`, `POST /api/webcam/analyze-frame`, `GET /api/webcam/stream`, `POST /api/webcam/reset-session`, `POST /api/video/inspect-upload`, `POST /api/video/validate-url`.
- **WebSockets:** `WS /ws/alerts`, `WS /stream/status` (`verify_websocket_token`, closes with WS `1008` when unauthorized).
- **Backend startup command:** `uvicorn api.main:app --host 0.0.0.0 --port 8000` (behind HTTPS/WSS reverse proxy such as Caddy/Nginx or CloudFront/ALB).

## 4. Required Vercel Environment Variables (Public Only — No Secrets)
- `API_BASE_URL` — `https://<your-ec2-tls-domain>`
- `WS_URL` — `wss://<your-ec2-tls-domain>`
- `SUPABASE_URL` — `https://wagrjftiwtegoukvfyud.supabase.co`
- `SUPABASE_ANON_KEY` — publishable anon key (`sb_publishable_...`)
- **NEVER** add `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, or `SURAKSHA_API_TOKEN` to Vercel.

## 5. Required Backend Environment Variables (EC2 `.env` / Server Only)
- `CORS_ALLOWED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000,https://surkashaedge.vercel.app`
- `SURAKSHA_API_TOKEN=<strong-random-token>` (required for cloud deployment mode)
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL` (server-side only)
- `DB_BACKEND=sqlite` (until PostgreSQL adapter is wired in a future phase)

## 6. CORS & Authentication Findings
- `api/cors_config.py` safely parses comma-separated `CORS_ALLOWED_ORIGINS`, rejects wildcard `*` when `allow_credentials=True`, and defaults to localhost origins when unset.
- `api/auth_guard.py` enforces Bearer token (`hmac.compare_digest`) for HTTP (`401`) and WebSockets (`1008`) whenever `SURAKSHA_API_TOKEN` is set.
- **Note on Vercel domain spelling:** The live Vercel domain is `https://surkashaedge.vercel.app` (single `s-u-r-k-a-s-h-a-e-d-g-e`). Keep `CORS_ALLOWED_ORIGINS` matched verbatim.

## 7. Offline Test Commands & Exact Results
- `python -m pytest surakshaedge/tests/unit/test_phase023a_cors.py surakshaedge/tests/unit/test_phase023b_supabase_rls_static.py surakshaedge/tests/unit/test_phase024_webcam_security.py -v`
  - Result: **`9 passed in 0.56s`** (exit `0`).
- `python -m ruff check surakshaedge/api/cors_config.py surakshaedge/api/auth_guard.py surakshaedge/api/main.py`
  - Result: **`All checks passed!`** (exit `0`).

## 8. EC2 Launch Prerequisites (Manual — Not Executed Here)
- **Instance:** `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`, currently **`stopped`**, 20 GB `gp3` EBS, SG `sg-07f7cbe09097ff053` with no open SSH `0.0.0.0/0`).
- **Public IP / DNS:** Not assumed; assigned dynamically on start (unless Elastic IP is attached).
- **HTTPS/WSS strategy:** Place TLS termination (e.g., Caddy with Let's Encrypt on port `443`) in front of `uvicorn` on `127.0.0.1:8000` so the HTTPS Vercel site can call `https://` and `wss://` without mixed-content blocks.
- **Stopped charges:** While stopped, `t3.medium` incurs `\$0/hr` compute; the 20 GB `gp3` EBS volume continues billing (`~\$1.60/mo` estimate). Verify exact credit balance in AWS Billing before starting.

## 9. Estimated Testing Window & Teardown Checklist
- **Suggested test window:** 1–2 hours (`~\$0.04–\$0.08` estimated compute for `t3.medium` in `us-east-1`).
- **Teardown:** Immediately run `.\surakshaedge\deployment\aws\stop.ps1 -InstanceId i-018a02fe7ba3cfa0c -Region us-east-1` after testing and verify state is `stopped`.

## 10. Outstanding Blockers
1. **HTTPS/WSS endpoint:** EC2 currently has no inbound port `443` / TLS reverse proxy configured.
2. **Frontend config wiring:** `dashboard/index.html` still issues relative `/health`, `/events`, `/cameras`, `/zones` calls on static Vercel; wiring it to `window.SURAKSHA_CONFIG.API_BASE_URL` / `WS_URL` (with clear `CONNECTING / CONNECTED / DISCONNECTED / ERROR` states) is required before live cross-origin connection.
3. **Manual AWS credit balance check:** Verify remaining credits and expiration in AWS Billing before starting `i-018a02fe7ba3cfa0c`.
