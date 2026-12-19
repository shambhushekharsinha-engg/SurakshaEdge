# Phase 0.14: PyAV Integration

Implemented in `edge/pyav_adapter.py` (`inspect_media_pyav()`, `MediaInspectionResult`).

- Uses `av` (PyAV) when installed for container inspection, codec identification, stream enumeration, duration, resolution, and audio/video availability.
- Falls back cleanly to OpenCV (`backend="opencv_fallback"`) when PyAV is not installed.
- Returns `corrupt=True` with explicit `error` for missing or unreadable media.
