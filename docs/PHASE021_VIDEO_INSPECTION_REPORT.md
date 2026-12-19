# Phase 0.21: Video Inspection Report
- Local upload (`POST /api/video/inspect-upload`) validates extension/size, uses UUID temp files with verified cleanup (`cleanup_verified: true`), and inspects via `edge/pyav_adapter.py`.
- URL validation (`POST /api/video/validate-url`) enforces SSRF protection and classifies URLs (`stage: "url_validation_only"`).
