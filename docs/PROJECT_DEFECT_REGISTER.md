# SurakshaEdge — Consolidated Defect Register

| ID | Severity | Component | Evidence | Status |
|---|---|---|---|---|
| **DEF-01** | **P1** | Deployment Sync | Vercel live site (`https://surkashaedge.vercel.app/`) does not yet include Phase 2.8 `#p28-truth-strip` (local `main` is ahead of `origin/main`). | **Open** (requires future push) |
| **DEF-02** | **P1** | Live Webcam | `SinglePersonFallDetector` (`edge/fall_detector.py`) is not wired into the live webcam loop. | **Open** (isolated by design) |
| **DEF-03** | **P2** | Audio Pipeline | Live webcam path is video-only (`audio_available: false`); no trained live microphone scream pipeline connected. | **Open** (honestly disclosed) |
| **DEF-04** | **P2** | Database | Supabase PostgreSQL is provisioned (fail-closed RLS) but backend still writes exclusively to local SQLite. | **Open** (planned future phase) |
| **DEF-05** | **P3** | UI Polish | On `390×844` mobile, the Esri pill slightly grazes the top-left corner of the Leaflet attribution bar (`~28×4.6px`). | **Open** (minor visual) |
