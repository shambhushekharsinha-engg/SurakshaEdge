# Phase 0.25 — Incident Persistence Report

## Implementation (`api/webcam.py` → `api/mission_control.py`)

When `FusionGate.update()` returns `ALERT` or `ADVISORY`, `_persist_incident()` writes a record to `api.mission_control._default_store` (`IncidentStore`, SQLite) containing:

- `incident_id`: unique `INC-XXXXXXXX` UUID prefix
- `created_at`: UTC ISO-8601 timestamp
- `alert_tier`: `ALERT` or `ADVISORY`
- `category`: `live_webcam_detection`
- `status`: `NEW`
- `is_simulated`: `False`
- `timeline.vision_result`: `persons=<N>, K_t=<score>`
- `timeline.audio_result`: `S_t=<score>` or `UNAVAILABLE`
- `timeline.missing_modalities`: `[]` or `["audio"]`
- `timeline.fusion_decision`: actual tier
- `timeline.processing_latency_ms`: measured frame latency in ms
- `timeline.reason`: fusion gate reason string

No incidents are persisted when:
- `tier == "NONE"`
- `status == "MODEL_UNAVAILABLE"`
- an inference exception occurs (`HTTP 500`)

## Protected Database

`data/mission_control_incidents.db` was preserved untouched. Persistence tests used an isolated `tmp_path / "incidents.db"`.
