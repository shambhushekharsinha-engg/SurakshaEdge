# Major Release Known Limitations
- Approved real-world dataset: `0` clips (`BLOCKED_NO_APPROVED_MEDIA`, 75-clip gate enforced).
- Optional native `supervision` and `av` (PyAV) wheels not installed in production venv (`opencv_fallback` active).
- MJPEG webcam stream is video-only (`audio_available: false`).
- Local demo mode lacks auth on Mission Control/webcam/upload routes.
