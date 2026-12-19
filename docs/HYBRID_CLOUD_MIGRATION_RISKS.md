# SurakshaEdge — Hybrid Cloud Migration Risk Register (Phase 2.1)

> **Status:** Audit & Planning Only (No migration implemented yet)
> **Baseline:** `main` @ `c246921`
> **Companion Document:** [`docs/HYBRID_CLOUD_MIGRATION_ARCHITECTURE.md`](file:///C:/SurakshaEdge/surakshaedge/docs/HYBRID_CLOUD_MIGRATION_ARCHITECTURE.md)

| ID | Risk | Severity | Impact | Mitigation | Rollback Strategy |
|---|---|---|---|---|---|
| R-01 | **Secret Leakage to Frontend** (`SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`) | Critical | Full DB & storage compromise | Strictly separate public (`SUPABASE_URL`, `SUPABASE_ANON_KEY`) vs server-only env vars; verify Vercel bundle contains no secrets in CI. | Rotate keys immediately in Supabase; redeploy Vercel & FastAPI. |
| R-02 | **Missing or Misconfigured RLS Policies** | Critical | Unauthorized incident read/write via anon key | Enable RLS on all tables before cutover; test with unauthenticated, `viewer`, `operator`, and `admin` JWTs. | Disable browser direct table access; route all DB ops through FastAPI service role. |
| R-03 | **WebSocket Auth / CORS Failures Cross-Origin** | High | Broken live alerts and telemetry on Vercel | Configure strict `CORS_ALLOWED_ORIGINS`; verify JWT on WS handshake (`verify_websocket_token`); test WSS over TLS in staging. | Fall back to Render same-origin serving (`render.yaml`). |
| R-04 | **Cold-Start Latency on Cloud Inference** | High | Slow `/simulate` or frame analysis (>3s SLA) | Pre-bake `yolov8n-pose.pt` (~6.5 MB) and `audio_cnn.onnx` (~110 KB) in container; measure cold-start vs warm instance in Phase 2.5. | Keep 1 warm replica during demos or fall back to Render / local server. |
| R-05 | **SQLite → PostgreSQL Data Loss or Drift** | High | Loss of `84` historical incident records | Export read-only SQLite snapshot; run idempotent batch import; verify row counts and SHA/JSONB fidelity before cutover. | Switch `DB_BACKEND=sqlite` to restore original local database immediately. |
| R-06 | **Overstating Capabilities in Cloud UI** | Medium | Evaluators discover `audio_available: false` or unintegrated fall detector | Keep explicit UI badges (`video-only`, `is_illustrative`, honest model attribution); do not enable experimental `audio_cnn_mivia_real.onnx` as default. | Immediate UI copy/badge hotfix via Vercel. |
| R-07 | **Supabase Free-Tier Auto-Pause** | Medium | Unexpected downtime during demos | Upgrade to paid tier for production or document pre-demo wake-up health check. | Switch `DB_BACKEND=sqlite` or use warm Render fallback. |
| R-08 | **SSRF Exposure on Cloud Host** | High | Internal cloud metadata / VPC probing via `/api/video/validate-url` | Preserve DNS/redirect/IP validation in `api/url_safety.py`; restrict outbound egress where supported by host. | Disable `/api/video/validate-url` via feature flag until patched. |
| R-09 | **Evidence Bucket Misconfiguration** | High | Public exposure of uploaded or snapshot media | Create `suraksha-evidence` as private; allow access solely via short-lived signed URLs issued by FastAPI. | Set bucket to private immediately and revoke active signed URLs. |
| R-10 | **Partial Migration / Split-Brain Writes** | Medium | Incidents written to both SQLite and PostgreSQL | Use a single active `DB_BACKEND` per environment; freeze writes during final cutover window. | Revert DNS/env flag to single authoritative backend. |
