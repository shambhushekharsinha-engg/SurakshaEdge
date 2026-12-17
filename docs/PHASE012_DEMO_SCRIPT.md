# Phase 0.12 Meeting Demo Script (5–7 Minutes)

## Startup
```powershell
cd C:\SurakshaEdge\surakshaedge
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

## Walkthrough
1. **System Health & Readiness**: `GET /api/mission-control/readiness` — show separate `software_health`, `model_availability`, `dataset_readiness` (8 demo-only, 0 evaluation-approved, 75-clip gate blocked), and `real_world_validation` (`BLOCKED_NO_APPROVED_MEDIA`).
2. **Controlled Fall Demo**: `POST /api/mission-control/demo/possible_fall_collapse` — show `SIMULATED DEMONSTRATION` badge and explainable multimodal timeline (`ALERT`).
3. **Cheering Non-Escalation**: `POST /api/mission-control/demo/loud_cheering_no_distress` — show loud audio alone stays `NONE`.
4. **Missing Audio & Uncertain**: Run `missing_audio_modality` (`ADVISORY`) and `uncertain_conflicting_evidence` (`UNCERTAIN`).
5. **Operator Lifecycle**: Transition the fall incident `NEW` -> `ACKNOWLEDGED` -> `INVESTIGATING` -> `RESOLVED` and inspect append-only `activity_history`.
