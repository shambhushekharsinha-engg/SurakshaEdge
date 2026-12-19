# Phase 0.18: Data Storage Map

Verified via `GET /api/mission-control/storage-audit`:
- **Raw Video Frames**: Volatile RAM only (zero continuous disk writes).
- **Uploaded Videos (`POST /api/video/inspect-upload`)**: `tempfile.TemporaryDirectory()` — deleted immediately after inspection (`cleanup_verified: true`).
- **Incident Metadata DB**: `data/mission_control_incidents.db` (SQLite, metadata & timeline only — no raw video).
- **Model Weights**: `models/yolov8n-pose.pt`, `models/audio_cnn.onnx`.
- **Reports & Manifests**: `reports/dataset/`, `reports/evaluation/`, `eval/labels.csv`.

```mermaid
flowchart LR
  Cam["Webcam / Upload / URL"] --> RAM["Volatile RAM / TempDir"]
  RAM --> Inf["Pose + Kinematics + Audio + Fusion"]
  Inf --> DB["SQLite: mission_control_incidents.db (Metadata Only)"]
  RAM -.-> Del["Auto-Cleared (Zero Raw Video Persistence)"]
```
