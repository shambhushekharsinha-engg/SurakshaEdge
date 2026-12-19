# SurakshaEdge — Final Privacy and Retention Policy

This policy aligns with the verified storage layout documented in [FINAL_STORAGE_ARCHITECTURE.md](FINAL_STORAGE_ARCHITECTURE.md).

## Core Guarantees

1. **Volatile RAM Processing for Live Webcam**: Both `POST /api/webcam/analyze-frame` and `GET /api/webcam/stream` decode and process frames in memory only (`privacy_mode: "VOLATILE_RAM_ONLY"`, `raw_footage_persisted: false`). No continuous disk writes are performed.
2. **In-Memory Encrypted Alert Packets**: AES-256-GCM 5-second ring buffer in `edge/privacy.py`.
3. **Sanitized Audit Exports**: `GET /api/mission-control/storage-audit/export` explicitly sets `contains_raw_footage: false` and `contains_credentials: false`.

## Retention Matrix

| Data Category | Location | Persistence | Retention Policy |
|---|---|---|---|
| Live webcam frames | Volatile RAM (`api/webcam.py`) | None | Never persisted to disk |
| Encrypted alert packets | In-memory ring buffer (`edge/privacy.py`) | Volatile | 5-second rolling window |
| Incident metadata | `data/mission_control_incidents.db` | Persistent (SQLite) | Retained until operator deletion |
| Edge event store | `results/events.db` | Persistent (SQLite) | Retained per operator policy |
| Uploaded / inspected media | `<OS temp>/surakshaedge` | Temporary | Removed after processing |
| Demo / test clips | `data/clips/` | Persistent | Manual operator retention |
| Audio assets | `data/audio/` | Persistent | Synthetic and voiceover assets |
| Model weights | `models/yolov8n-pose.pt`, `models/audio_cnn.onnx` | Persistent | Pinned release weights |
| Evaluation annotations | `eval/` | Persistent | Read-only unless edited by operator |
| Reports & logs | `results/`, `reports/` | Persistent | Audit and evaluation outputs |

## Protected User Files

The following files are preserved untouched during this upgrade:
- `eval/labels.csv`
- `results/field_soak_report.json`
- `results/eval_val.json`
