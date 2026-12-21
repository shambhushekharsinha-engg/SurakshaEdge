# SurakshaEdge Phase 2.8 — Product & Runtime Truthfulness Audit

| Priority | Issue | Evidence | Fix / Status |
|---|---|---|---|
| **P0** | Static global `LIVE` badge did not distinguish API, model, audio, and store states | `dashboard/index.html` header badges | Added `#p28-truth-strip` deriving `API`, `MODEL`, `WEBCAM AUDIO`, and `INCIDENT STORE` states dynamically from `/health` and `/api/webcam/status` (defaults to `NOT VERIFIED`). |
| **P0** | Audio availability disclosure needed explicit visibility | `api/webcam.py` reports `stats.audio_available: false` | Explicitly shows `WEBCAM AUDIO: VIDEO-ONLY (audio_available: false)` unless backend returns `true`. |
| **P1** | SQLite vs Supabase persistence ambiguity | `data/mission_control_incidents.db` is authoritative locally | Explicitly labels `INCIDENT STORE: SQLite local architecture`. |
| **P2** | Mobile map dark void & white Leaflet attribution | Verified live in Phase 2.4 | Previously fixed in `aa5d2f0` and verified `PASS` on `390×844`. |
| **P3** | `SinglePersonFallDetector` not wired into live webcam loop | `edge/fall_detector.py` | Kept isolated; explicitly disclosed as `NOT_INTEGRATED` in live webcam claims. |
