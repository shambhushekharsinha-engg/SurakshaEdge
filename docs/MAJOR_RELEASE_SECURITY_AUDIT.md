# Major Release Security Audit
- **SSRF Protection (`api/url_safety.py`)**: Blocks non-HTTP(S), `localhost`, `metadata.google.internal`, private/loopback/link-local/reserved IPv4 & IPv6.
- **Upload Safety (`api/video_upload.py`)**: Extension allowlist (`.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`), 100 MB limit, UUID temp filenames, auto-deleted `TemporaryDirectory`.
- **Concurrency (`api/webcam.py`)**: `_stream_lock` prevents duplicate MJPEG sessions (HTTP `409`).
- **Limitation**: Local demo mode does not enforce authentication on Mission Control/webcam/upload endpoints; do not expose publicly without auth & TLS.
