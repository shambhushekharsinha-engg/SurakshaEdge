# SurakshaEdge — Hybrid Cloud Migration Architecture (Phase 2.1)

> **Status:** Audit & Planning Only (No migration implemented yet)
> **Baseline:** `main` @ `c246921` (descendant of `bd29e9b`, ahead of `origin/main` by 53 commits)
> **Date:** 2026-12-20

---

## 1. Target Architecture Diagram

```mermaid
flowchart LR
  subgraph Client["Operator Browser"]
    UI["Dashboard SPA (dashboard/index.html)"]
    CAM["Browser Webcam (getUserMedia)"]
  end

  subgraph Edge["Vercel (Frontend Hosting)"]
    STATIC["Static HTML / CSS / JS Assets"]
    ENV["Runtime Config Injection (API_BASE_URL, WS_URL, SUPABASE_URL)"]
  end

  subgraph Supa["Supabase (Data, Auth & Storage)"]
    AUTH["Supabase Auth (JWT / OIDC)"]
    PG["PostgreSQL + RLS (incidents, cameras, zones, audit_logs)"]
    BUCKET["Private Storage Bucket (evidence-clips / snapshots)"]
  end

  subgraph Inf["Dedicated Cloud Inference (Modal / RunPod)"]
    API["FastAPI Service (api/main.py)"]
    YOLO["YOLOv8-Pose (models/yolov8n-pose.pt, ~6.5 MB)"]
    ONNX["Audio CNN ONNX (models/audio_cnn.onnx, ~110 KB)"]
    FUSE["Temporal Fusion & Mission Control"]
  end

  subgraph Fallback["Temporary Fallback"]
    RENDER["Render Web Service (render.yaml)"]
  end

  UI -->|"HTTPS"| STATIC
  UI -->|"Sign-in / Refresh"| AUTH
  CAM -->|"Controlled Frame POST"| API
  UI -->|"REST + Bearer JWT"| API
  UI -->|"WSS /ws/alerts, /stream/status"| API
  API -->|"Verify JWT / Service Role"| AUTH
  API -->|"SQL / PostgREST"| PG
  API -->|"Signed Upload / Read URLs"| BUCKET
  API --> YOLO
  API --> ONNX
  API --> FUSE
  UI -.->|"Rollback target"| RENDER
```

---

## 2. Component Ownership Matrix

| Component | Target Host | Responsibility | Current Source |
|---|---|---|---|
| Static Dashboard UI | **Vercel** | Serves `dashboard/index.html`, CSS design system, JS event handlers, responsive layouts (360px–1920px). | `dashboard/index.html` |
| Operator Authentication | **Supabase Auth** | Issues short-lived JWTs, manages sessions, roles (`operator`, `admin`, `viewer`). | Replaces single shared `SURAKSHA_API_TOKEN` in `api/auth_guard.py` (kept as fallback during migration). |
| Incident & Metadata DB | **Supabase PostgreSQL** | Durable relational storage for incidents, state transitions, cameras, zones, and audit logs with RLS. | Replaces `data/mission_control_incidents.db` (`69,632 bytes`, SQLite). |
| Evidence Storage | **Supabase Storage** | Private, encrypted object storage for optional opted-in evidence snapshots/clips accessed via signed URLs. | Currently volatile RAM for webcam; temp files cleaned on exit for uploads. |
| Real-Time Inference & API | **Dedicated Cloud Inference** (Modal / RunPod) | FastAPI server, YOLOv8-Pose, Audio CNN ONNX, kinematics, temporal fusion, SSRF-safe URL validation, WebSockets. | `api/main.py`, `api/webcam.py`, `api/video_upload.py`, `api/mission_control.py`, `api/url_safety.py`, `edge/*`. |
| Temporary Fallback | **Render** | Existing `render.yaml` deployment remains warm as a rollback target during staged cutover. | `render.yaml`, `DEPLOYMENT.md`. |

---

## 3. API & WebSocket Inventory and Traffic Flow

| Method / Proto | Path | Auth (Current) | Target Owner | Notes |
|---|---|---|---|---|
| `GET` | `/` | Public | Vercel (UI) / FastAPI (redirect) | Dashboard entry point. |
| `GET` | `/health` | Public | FastAPI | Liveness & readiness probe. |
| `GET` | `/events` | Token (if set) | FastAPI | Recent alert events. |
| `GET` | `/cameras` | Token (if set) | FastAPI (reads Supabase PG) | Camera node registry. |
| `GET` | `/zones` | Token (if set) | FastAPI (reads Supabase PG) | Monitoring zone polygons. |
| `POST` | `/inspect-url` | Token (if set) | FastAPI | Legacy URL inspection route. |
| `WS` | `/ws/alerts` | `verify_websocket_token` | FastAPI | Real-time alert push. |
| `WS` | `/stream/status` | `verify_websocket_token` | FastAPI | Live telemetry / latency metrics. |
| `GET` | `/api/mission-control/readiness` | `verify_deployment_token` | FastAPI | System readiness summary. |
| `GET` | `/api/mission-control/storage-audit` | `verify_deployment_token` | FastAPI | Reports actual DB, model & temp storage stats. |
| `GET` / `POST` | `/api/mission-control/incidents` | `verify_deployment_token` | FastAPI → Supabase PG | Incident listing & creation. |
| `POST` | `/api/mission-control/incidents/{incident_id}/transition` | `verify_deployment_token` | FastAPI → Supabase PG | Lifecycle state transition. |
| `POST` | `/api/mission-control/demo/{scenario_id}` | `verify_deployment_token` | FastAPI | Synchronous demo scenario trigger. |
| `GET` | `/api/webcam/status` | `verify_deployment_token` | FastAPI | `avg_latency_ms`, `p50`, `p95`, `audio_available: false`. |
| `POST` | `/api/webcam/analyze-frame` | `verify_deployment_token` | FastAPI | Video-only frame inference (no audio). |
| `GET` | `/api/webcam/stream` | `verify_deployment_token` | FastAPI | MJPEG stream (volatile RAM). |
| `POST` | `/api/webcam/reset-session` | `verify_deployment_token` | FastAPI | Resets bounded `_latencies_ms` deque and session state. |
| `POST` | `/api/video/inspect-upload` | `verify_deployment_token` | FastAPI | Local video upload inspection (PyAV / OpenCV fallback). |
| `POST` | `/api/video/validate-url` | `verify_deployment_token` | FastAPI | SSRF-safe URL validation (`api/url_safety.py`). |

**Traffic Flow:**
- Browser loads static UI from **Vercel**.
- Runtime config points API requests (`HTTPS`) and WebSockets (`WSS`) to the **FastAPI** inference origin with strict CORS allow-listing.
- **No** inference endpoints run on Vercel serverless functions (incompatible with PyTorch/Ultralytics/OpenCV sizes and WebSockets).

---

## 4. Authentication & Authorization Flow

1. **Current State:** `api/auth_guard.py` enforces `SURAKSHA_API_TOKEN` for HTTP (`verify_deployment_token`) and WebSockets (`verify_websocket_token`). When unset, local-demo mode runs without auth (development only).
2. **Target State:**
   - Operator signs in via **Supabase Auth** in the browser; receives a short-lived JWT access token and refresh token.
   - Browser sends `Authorization: Bearer <jwt>` on REST calls and passes the token via query/subprotocol during WebSocket handshake.
   - FastAPI verifies the JWT signature against Supabase JWKS (or `SUPABASE_JWT_SECRET`) before accepting protected HTTP or WS requests.
   - **Row-Level Security (RLS)** in PostgreSQL restricts reads/writes by role (`viewer`: read-only; `operator`: create/transition incidents; `admin`: manage cameras/zones).
   - FastAPI uses a server-only service role key exclusively for background ingestion and never exposes it to the client.
   - Dual-mode transition window: accept either valid Supabase JWT or legacy `SURAKSHA_API_TOKEN` until cutover completes, then retire the shared token for production.

---

## 5. Database Migration Design (SQLite → Supabase PostgreSQL)

Current SQLite database: `data/mission_control_incidents.db` (`69,632 bytes`, `84` incident rows observed during Phase 1.0 UI verification).

**Target PostgreSQL Schema (Conceptual):**
- `incidents`: preserves all existing SQLite columns (`incident_id` PK, timestamps, risk tier, fusion/kinematic/audio scores, status, source metadata, evidence JSONB, `created_at`, `updated_at`).
- `incident_transitions`: append-only audit trail (`id` UUID PK, `incident_id` FK, `from_state`, `to_state`, `actor_id`, `reason`, `ts`).
- `cameras`: node registry (`camera_id` PK, label, coordinates, zone_id, status).
- `zones`: polygon geofences (`zone_id` PK, name, geojson/polygon JSONB, priority).
- **Migration Steps:**
  1. Export SQLite schema & data as read-only snapshot (never mutate original `data/mission_control_incidents.db`).
  2. Apply PostgreSQL migrations with indexes on `(status, created_at)` and `(source_id, created_at)`.
  3. Run idempotent batch import and verify exact row counts (`84` incidents) and checksums.
  4. Enable RLS policies before granting browser/service access.
  5. Feature-flag `DB_BACKEND=sqlite|postgres` in FastAPI so rollback is a single env-var switch.

---

## 6. Evidence Storage Design (Supabase Private Bucket)

- **Default Privacy Posture:** Live webcam monitoring remains **volatile RAM, zero disk writes**. No raw video is persisted unless explicitly opted in.
- **Bucket Configuration:** Private bucket `suraksha-evidence` with public access disabled.
- **Access Control:**
  - Upload performed only by FastAPI using the server-side service role key.
  - Operator UI retrieves thumbnails/clips exclusively via short-lived **signed URLs** (e.g. 5–15 min TTL) issued after JWT authorization.
- **Retention & Audit:** Metadata row stored in PostgreSQL linking `incident_id` → `object_path`, `sha256`, `expires_at`. Lifecycle job purges expired objects.

---

## 7. Dedicated Cloud Inference Deployment Design (Modal / RunPod)

- **Model Inventory (Verified Sizes):**
  - `models/yolov8n-pose.pt`: `6,832,633 bytes` (~6.5 MB)
  - `models/audio_cnn.onnx`: `113,075 bytes` (~110 KB)
  - *(Note: `models/audio_cnn_mivia_real.onnx` is an experimental pilot only and must NOT replace `models/audio_cnn.onnx`.)*
- **Known Inference Limitations (Honest Disclosure):**
  - Live webcam path is **video-only** (`audio_available: false`).
  - `SinglePersonFallDetector` (`edge/fall_detector.py`) is **not** wired into the live webcam loop yet.
  - Independent `MIVIA_DB4_dist/testing/` evaluation is still pending.
- **Container & Runtime Requirements:**
  - Python 3.11+, FastAPI, Uvicorn, OpenCV (headless), Ultralytics, ONNXRuntime, optional PyAV / Supervision (OpenCV fallback preserved).
  - Pre-bake model weights into the container image or mount read-only volume to avoid cold-start downloads.
  - **Sizing Guidance (To Be Measured in Staging):** Measure startup RAM, model-load RAM, peak inference RAM, CPU vs GPU latency (`p50`/`p95`), and max concurrent sessions before committing to instance size. Do not hardcode unverified throughput claims.
  - Configure healthcheck on `GET /health` with graceful shutdown for active WebSocket clients.

---

## 8. Environment Variable Matrix

| Variable | Vercel | FastAPI (Cloud Inf) | Supabase | Purpose |
|---|---|---|---|---|
| `VITE_API_BASE_URL` / `API_BASE_URL` | Yes (public) | — | — | HTTPS origin of FastAPI service |
| `VITE_WS_URL` / `WS_URL` | Yes (public) | — | — | WSS origin for `/ws/alerts`, `/stream/status` |
| `SUPABASE_URL` | Yes (public) | Yes | Managed | Project URL |
| `SUPABASE_ANON_KEY` | Yes (public) | — | Managed | Browser auth client key (protected by RLS) |
| `SUPABASE_SERVICE_ROLE_KEY` | **NEVER** | Yes (secret) | Managed | Server-only DB & storage writes |
| `SUPABASE_JWT_SECRET` / JWKS URL | **NEVER** | Yes (secret) | Managed | JWT signature verification |
| `DATABASE_URL` | **NEVER** | Yes (secret) | Managed | PostgreSQL connection string |
| `DB_BACKEND` | — | Yes (`sqlite`/`postgres`) | — | Dual-backend feature flag |
| `SURAKSHA_API_TOKEN` | — | Optional (legacy) | — | Temporary fallback during migration |
| `CORS_ALLOWED_ORIGINS` | — | Yes | — | Strict allow-list for Vercel domain(s) |
| `EVIDENCE_BUCKET` | — | Yes | Managed | Private bucket name (`suraksha-evidence`) |

---

## 9. Local Development Architecture

- Developer runs FastAPI locally with `DB_BACKEND=sqlite` pointing to local `data/mission_control_incidents.db` (or a temporary copy for tests).
- Dashboard served directly by FastAPI at `http://localhost:8000` (same-origin, zero CORS friction).
- Optional `.env.local` for testing against a non-production Supabase staging project.

---

## 10. Staging & Production Environments

| Environment | Frontend | Inference | Database | Auth |
|---|---|---|---|---|
| **Local** | FastAPI static | Local CPU | SQLite | Local demo / optional token |
| **Staging** | Vercel Preview URL | Modal / RunPod dev | Supabase Staging | Supabase Auth (test users) |
| **Production** | Vercel Prod Domain | Modal / RunPod prod | Supabase Prod (backups on) | Supabase Auth + RLS enforced |

---

## 11. Rollback Strategy

1. **Frontend:** Vercel instant rollback to previous deployment or point `API_BASE_URL` back to Render (`render.yaml`).
2. **Backend / DB:** Set `DB_BACKEND=sqlite` to fall back to local SQLite snapshot; re-enable Render fallback service.
3. **Auth:** Temporarily accept legacy `SURAKSHA_API_TOKEN` if Supabase Auth experiences an outage.
4. **Data Safety:** Original `data/mission_control_incidents.db` is never deleted or overwritten during migration.

---

## 12. Cost & Quota Considerations

- **Vercel:** Free/Hobby tier covers static HTML/CSS/JS hosting and preview deployments within bandwidth limits.
- **Supabase:** Free tier includes 500 MB PostgreSQL, 1 GB Storage, and 50k MAUs; note that free-tier projects pause after inactivity unless upgraded or pinged.
- **Dedicated Cloud Inference (Modal / RunPod):** Scale-to-zero reduces idle cost but introduces cold-start latency for PyTorch/YOLOv8-Pose; evaluate warm-instance cost vs demo latency SLA during Phase 2.2 staging benchmarks.
- **Render (Temporary Fallback):** Free tier spins down on idle; keep only until Vercel + Cloud Inference cutover is verified.

---

## 13. Security Risks Summary

See [`docs/HYBRID_CLOUD_MIGRATION_RISKS.md`](file:///C:/SurakshaEdge/surakshaedge/docs/HYBRID_CLOUD_MIGRATION_RISKS.md) for the full risk register, severity ratings, mitigations, and rollback triggers.

Key highlights:
- Never ship `SUPABASE_SERVICE_ROLE_KEY` or `DATABASE_URL` to Vercel/browser.
- Enforce strict CORS allow-listing (`CORS_ALLOWED_ORIGINS`) — never `*` with credentials.
- Enforce RLS on all Supabase tables before exposing `SUPABASE_ANON_KEY`.
- Preserve SSRF protections in `api/url_safety.py` on cloud inference hosts.

---

## 14. Phased Migration Sequence

1. **Phase 2.1 (Current):** Architecture audit & risk register (docs only).
2. **Phase 2.2:** Extract runtime config in `dashboard/index.html` (remove hardcoded localhost assumptions), add `CORS_ALLOWED_ORIGINS`, deploy static UI to **Vercel Preview**.
3. **Phase 2.3:** Provision **Supabase Staging**, apply schema + RLS, add `DB_BACKEND=postgres` adapter behind feature flag, migrate read-only snapshot of SQLite incidents and verify row counts.
4. **Phase 2.4:** Wire **Supabase Auth** JWT verification into `api/auth_guard.py` (HTTP + WebSocket) with dual-mode fallback to `SURAKSHA_API_TOKEN`.
5. **Phase 2.5:** Deploy **FastAPI** container to Modal / RunPod staging; measure RAM, cold-start, and CPU/GPU latency (`N>=30`).
6. **Phase 2.6:** E2E verification across Vercel + Supabase + Cloud Inference; cut over production DNS/env vars; retain Render fallback for 7-day soak before decommissioning.

---

## 15. Acceptance Criteria

- Static UI loads on Vercel with zero JS errors and no hardcoded `localhost` URLs.
- All protected HTTP and WebSocket endpoints reject missing/invalid JWTs with HTTP 401 / WS close.
- PostgreSQL contains exact migrated incident history (`84` baseline rows + verified checksums) with RLS enabled.
- Evidence bucket is private; objects are accessible only via short-lived signed URLs.
- Live webcam monitoring remains video-only (`audio_available: false`) and accurately labeled unless audio is added.
- Render rollback path verified end-to-end before Phase 2.6 sign-off.
