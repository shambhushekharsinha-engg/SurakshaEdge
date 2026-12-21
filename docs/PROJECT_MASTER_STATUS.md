# SurakshaEdge — Project Master Status

- **Baseline:** `main` @ `7cb1742` (Phase 2.8 merged locally; **38/38 local branches merged**)
- **Frontend:** `dashboard/index.html` + `dashboard/config.js` (deployed live on Vercel Hobby: `https://surkashaedge.vercel.app/`).
- **Tunnel:** ngrok Free (`https://limeade-effective-silver.ngrok-free.dev` → `http://127.0.0.1:8000`).
- **Backend:** FastAPI (`api/main.py`), CORS allowlist (`api/cors_config.py`), token auth (`api/auth_guard.py`), webcam (`api/webcam.py`), Mission Control (`api/mission_control.py`), upload (`api/video_upload.py`), URL safety (`api/url_safety.py`).
- **Storage:** **SQLite** (`data/mission_control_incidents.db`) is authoritative locally. Supabase (`SurakshaEdge-Staging`, `wagrjftiwtegoukvfyud`) has fail-closed RLS tables and private `suraksha-evidence` bucket provisioned, **not** yet wired as active backend writer.
- **AWS EC2 Reserve:** `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`, 20 GB `gp3` EBS) — **`stopped`**.
- **Known Limitations:** Live webcam is **video-only** (`audio_available: false`); `SinglePersonFallDetector` (`edge/fall_detector.py`) is **not** wired into the live webcam loop; missing model weights fail closed as `MODEL_UNAVAILABLE`.
