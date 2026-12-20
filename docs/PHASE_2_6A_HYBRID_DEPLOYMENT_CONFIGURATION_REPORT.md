# SurakshaEdge Phase 2.6A — Hybrid Deployment Configuration Foundation Report

> **Final Decision:** `PASS — HYBRID DEPLOYMENT CONFIGURATION READY`

## 1. Git State
- **Branch:** `main` (local commit only — **not pushed**, **not deployed**, **EC2 untouched & stopped**, **no cloud/tunnel operations performed**)
- **Starting SHA:** `4ba795f`
- **Final SHA:** recorded in the commit containing this report

## 2. Files Added
- `deployment/aws/surakshaedge-api.service.example` — FastAPI systemd template bound strictly to loopback (`--host 127.0.0.1 --port 8000`) with `EnvironmentFile=/etc/surakshaedge/env`.
- `deployment/aws/env.backend.example` — Sanitized EC2 backend env template with placeholders only (no secrets, no invented ngrok domain).
- `deployment/aws/vercel-config.example.js` — Sanitized `window.__SURAKSHA_CONFIG__` injection example containing public keys/URLs only (`https://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>`, `wss://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>`).
- `tests/unit/test_phase026a_hybrid_config.py` — Offline tests verifying loopback binding, placeholder-only env templates, and zero secrets in frontend config.
- `docs/PHASE_2_6A_HYBRID_DEPLOYMENT_CONFIGURATION_REPORT.md` — This report.

## 3. Verification Classification
- **Offline verified:** `pytest` (Phases 2.3A–2.6A + webcam security) → **`26 passed, 1 warning in 0.54s`**; `ruff check` → **`All checks passed!`**.
- **Manual prerequisites before live test:**
  1. Verify AWS credit eligibility/balance and budget alerts in AWS Billing.
  2. Obtain assigned ngrok Free development domain and `NGROK_AUTHTOKEN`.
  3. Start `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`), populate `/etc/surakshaedge/env`, start `surakshaedge-api` + ngrok agent, and inject the public ngrok domain into Vercel frontend config.
  4. Immediately stop `i-018a02fe7ba3cfa0c` after testing via `deployment/aws/stop.ps1`.
