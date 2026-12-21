# SurakshaEdge — Project Feature Matrix

| Feature | Implementation | Verification | Current Status | Limitation |
|---|---|---|---|---|
| FastAPI REST (`/health`, `/events`, `/cameras`, `/zones`) | `api/main.py` | Automated + Live Browser | `IMPLEMENTED_AND_TESTED` | — |
| WebSocket Alerts (`/ws/alerts`) | `api/main.py`, `api/auth_guard.py` | Automated + Live Browser | `IMPLEMENTED_AND_TESTED` | Auth required when `SURAKSHA_API_TOKEN` set |
| Frontend Runtime Config (`SURAKSHA_CONFIG`, `apiFetch`) | `dashboard/config.js`, `dashboard/index.html` | Automated (`test_phase024b/c`, `025c`) | `IMPLEMENTED_AND_TESTED` | Vercel currently points to live ngrok dev URL |
| ngrok Free Tunnel + Strict Hostname Check | `dashboard/config.js`, `deployment/aws/ngrok.yml.example` | Automated + Live Browser | `IMPLEMENTED_AND_TESTED` | Free tier browser interstitial bypassed on API calls only |
| Runtime Truthfulness Strip (`#p28-truth-strip`) | `dashboard/index.html` | Automated (`test_phase028_runtime_truthfulness.py`) | `IMPLEMENTED_AND_TESTED` | Local `main` only (not yet pushed to Vercel) |
| Local Webcam Pipeline | `api/webcam.py` | Automated status/privacy tests | `IMPLEMENTED_NOT_FULLY_TESTED` | **Video-only** (`audio_available: false`); manual live capture pending |
| `SinglePersonFallDetector` | `edge/fall_detector.py` | Unit tests + UR Fall Phase 0.30 held-out | `CONFIGURED_NOT_CONNECTED` | **Not** wired into live webcam loop |
| SQLite Incident Persistence | `api/mission_control.py` | Automated tests | `IMPLEMENTED_AND_TESTED` | Authoritative local store |
| Supabase PostgreSQL + Private Bucket | `supabase/migrations/001_initial_incidents.sql` | Provisioned + static RLS tests | `CONFIGURED_NOT_CONNECTED` | Fail-closed RLS; not active backend writer |
| AWS EC2 Demo Reserve (`t3.medium`) | `deployment/aws/*.ps1` | Launched & stopped manually | `CONFIGURED_NOT_CONNECTED` | Currently **`stopped`** (`$0/hr` compute) |
