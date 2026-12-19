# SurakshaEdge Phase 2.3A — Hybrid Deployment Architecture

> **Status:** Foundation Prepared Only (Not Deployed)
> **Branch:** `feature/phase023-hybrid-deployment-foundation`

```mermaid
flowchart LR
  UI["Browser / Vercel Hobby (dashboard/config.js)"] -->|"HTTPS / WSS"| EC2["AWS EC2 t3.medium (Demo-Only FastAPI)"]
  EC2 -->|"Server-side service_role"| PG["Supabase PostgreSQL (RLS Enabled)"]
  EC2 -->|"Signed URLs (Private)"| S3["Supabase Storage (suraksha-evidence)"]
  UI -.->|"Fallback"| LOCAL["Local Inference (localhost:8000)"]
  UI -.->|"Fallback"| RENDER["Render (render.yaml)"]
  EC2 -.->|"Inactive optional adapter"| MODAL["Modal (deployment/modal/)"]
```

- **Auth:** Operator credentials stay server-side; frontend receives only `API_BASE_URL`, `WS_URL`, `SUPABASE_URL`, and `SUPABASE_ANON_KEY`.
- **Webcam transport:** Video-only (`audio_available: false`), volatile RAM by default; no raw footage uploaded automatically.
- **Incident persistence:** SQLite locally; PostgreSQL migration ready in `supabase/migrations/001_initial_incidents.sql` with fail-closed RLS.
- **Cost & teardown:** Run `deployment/aws/stop.ps1` after every demo; keep AWS Budget alerts at \$5 and \$10/mo.
