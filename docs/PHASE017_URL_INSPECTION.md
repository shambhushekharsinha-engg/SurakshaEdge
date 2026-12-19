# Phase 0.17: URL Inspection
Implemented in `api/url_safety.py` (`validate_and_classify_url()`). Classifies direct media URLs (`.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`), supported platform hosts (YouTube), unsupported webpages, invalid URLs, and SSRF-blocked targets.
