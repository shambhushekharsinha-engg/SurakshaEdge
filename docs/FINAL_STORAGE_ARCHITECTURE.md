# SurakshaEdge — Final Storage Architecture

This document records the **actual, verified** storage locations in this repository as inspected via `GET /api/mission-control/storage-audit` and `GET /api/mission-control/storage-audit/export`.

## Summary

- **Live Webcam Frames**: Processed in volatile RAM only (`api/webcam.py`). Zero continuous disk writes.
- **Encrypted Alert Packets**: AES-256-GCM in-memory 5-second ring buffer (`edge/privacy.py`).
- **Incident Metadata Database**: SQLite at `data/mission_control_incidents.db`.
- **Edge Event Store Database**: SQLite at `results/events.db`.
- **Model Weights**:
  - `models/yolov8n-pose.pt` (6.83 MB)
  - `models/audio_cnn.onnx` (113 KB)
- **Temporary Media Directory**: `<OS temp>/surakshaedge` (used during temporary URL/file inspection).
- **Demo/Test Clips**: `data/clips/` (manual operator retention; excluded from live webcam capture).
- **Audio Assets**: `data/audio/` (synthetic and voiceover assets).
- **Evaluation Annotations**: `eval/` (read-only unless edited by operator; protected user files preserved).
- **Reports & Logs**: `results/` and `reports/`.

## Retention Rules

| Data Category | Persistence | Retention Policy |
|---|---|---|
| Live webcam frames | Volatile RAM only | Never persisted to disk |
| Incident records | Persistent (SQLite) | Retained until operator deletion |
| Uploaded / inspected media | Temporary | Removed after processing |
| Model weights | Persistent | Pinned release weights |
| Evaluation annotations | Persistent | Read-only unless edited by operator |

## API Verification

- `GET /api/mission-control/storage-audit` — live filesystem scan returning actual paths, file counts, byte sizes, SQLite record counts, and disk capacity.
- `GET /api/mission-control/storage-audit/export` — sanitized JSON audit export (`contains_raw_footage: false`, `contains_credentials: false`).
