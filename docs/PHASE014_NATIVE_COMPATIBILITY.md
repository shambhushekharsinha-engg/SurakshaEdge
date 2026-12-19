# Phase 0.14 Native Compatibility

- **Runtime**: Python `3.13.3` (Windows AMD64)
- **Production venv**: `supervision` = not installed; `av` (PyAV) = not installed. Both optional adapters run via `opencv_fallback`.
- **Isolated venv native test**: Blocked by offline sandbox (`PyPI` / TLS). Run locally in an isolated venv to compare native `av.open()` vs OpenCV `VideoCapture` and native `supervision` annotators.
