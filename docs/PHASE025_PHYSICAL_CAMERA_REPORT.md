# Phase 0.25 — Physical Camera Report

## Status: **BLOCKED**

Physical camera hardware could not be accessed from this environment. Per task policy, mock camera frames were NOT substituted for physical hardware acceptance.

## Environment Probe

- **Python:** `3.13.3`
- **OpenCV:** `5.0.0`
- **PyTorch:** `2.13.0+cpu`
- **Ultralytics:** `8.4.92`
- **Model files present:**
  - `models/yolov8n-pose.pt` (`6,832,633` bytes)
  - `models/audio_cnn.onnx` (`113,075` bytes)

## Camera Device Check

| Backend | Result |
|---|---|
| Default (`cv2.VideoCapture(0)`) | `opened: False`, `read_ok: False` |
| DirectShow (`cv2.CAP_DSHOW`) | `opened: False` |
| Media Foundation (`cv2.CAP_MSMF`) | `opened: False` |

## Acceptance Checklist

| Item | Status |
|---|---|
| Camera permission | BLOCKED (no accessible device) |
| Frame receipt from hardware | BLOCKED |
| Input FPS / Processed FPS (hardware) | BLOCKED |
| p50 / p95 latency (hardware) | BLOCKED |
| Dropped frames (hardware) | BLOCKED |
| Physical disconnect / reconnect | BLOCKED |
| Browser E2E with physical webcam | BLOCKED |
