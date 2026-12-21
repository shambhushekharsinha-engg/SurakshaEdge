# SurakshaEdge Phase 2.7B — Live Incident Pipeline Reliability Report

> **Final Decision:** `PARTIAL PASS — IMPLEMENTATION COMPLETE, MANUAL VERIFICATION PENDING`

## 1. Git State
- **Branch:** `main` (local commit only — **not pushed**, **no cloud/EC2/Supabase/Vercel changes**)
- **Starting SHA:** `00afc07`
- **Final SHA:** recorded in the commit containing this report
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, `results/ur_fall_*.json`, all model weights).

## 2. Files Added
- `tests/unit/test_phase027b_incident_pipeline.py` — Automated checks for `/api/webcam/status` (`stats.audio_available: false`, `privacy_mode: VOLATILE_RAM_ONLY`, `raw_footage_persisted: false`), `/health` live payload structure, and invalid/NaN/inf score rejection.
- `docs/PHASE_2_7B_LIVE_INCIDENT_VERIFICATION_GUIDE.md` — Repeatable 10-step manual verification guide for Vercel → ngrok → local FastAPI.
- `docs/PHASE_2_7B_LIVE_INCIDENT_PIPELINE_REPORT.md` — This report.

## 3. Pipeline & Honesty Notes
- **Authoritative DB:** Local **SQLite** (`data/mission_control_incidents.db`). Supabase remains provisioned (fail-closed RLS, private bucket) but is not the active writer.
- **Audio & Fall Detector:** Live webcam remains **video-only** (`audio_available: false`). `SinglePersonFallDetector` (`edge/fall_detector.py`) remains isolated (not wired into live webcam loop).
- **Test Results:**
  - `python -m pytest surakshaedge/tests/unit/test_phase027b_incident_pipeline.py -v` → **`3 passed, 1 warning in 0.52s`**
  - `python -m ruff check surakshaedge/tests/unit/test_phase027b_incident_pipeline.py` → **`All checks passed!`**
  - Prior Phase 2.3A–2.6A + webcam security tests remain passing (`26 passed` in Phase 2.7A).
- **Manual physical webcam & live incident persistence verification:** **`PENDING`** (follow `docs/PHASE_2_7B_LIVE_INCIDENT_VERIFICATION_GUIDE.md`).
