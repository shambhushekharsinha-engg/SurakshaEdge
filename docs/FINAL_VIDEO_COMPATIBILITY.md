# SurakshaEdge — Final Video Compatibility

This document records the video input and streaming compatibility verified in the current implementation.

## Supported Paths

| Source | Handler | Notes |
|---|---|---|
| Base64 JPEG frame | `POST /api/webcam/analyze-frame` (`api/webcam.py`) | Strips optional data-URL prefix (`split(",")[-1]`), decodes via `cv2.imdecode(..., cv2.IMREAD_COLOR)` in volatile RAM. Returns HTTP `400` on malformed payloads or undecodable images. |
| Local USB / built-in webcam | `GET /api/webcam/stream?camera=<index>` (`api/webcam.py`) | Uses `cv2.VideoCapture(camera)`, overlays tier and `K` score, encodes frames with `cv2.imencode(".jpg", frame)`, and streams as `multipart/x-mixed-replace; boundary=frame`. |
| Uploaded / inspected media | Temporary directory (`<OS temp>/surakshaedge`) | Used during temporary URL/file inspection; removed after processing. |
| Demo / test clips | `data/clips/` | Manual operator retention; excluded from live webcam capture. |

## Dependency Requirements

Live webcam frame analysis and MJPEG streaming require local `cv2`, `numpy`, `ultralytics`, and `torch` packages. When those packages are not installed, both endpoints return HTTP `501` with an explicit diagnostic detail rather than failing silently or faking detections.

## Audio Handling

- `POST /api/webcam/analyze-frame` accepts an optional `audio_score` float (clamped to `[0.0, 1.0]`). `audio_available` is reported as `true` only when `s_score > 0.0`.
- `GET /api/webcam/stream` runs video-only inference and explicitly reports `last_s_score: 0.0` and `audio_available: false`.
