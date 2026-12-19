# Phase 0.24: Auth & Security Report
- `verify_deployment_token` (`api/auth_guard.py`) wired onto `GET /api/webcam/status` and `POST /api/webcam/analyze-frame`.
- Deployment mode (`SURAKSHA_API_TOKEN` set) rejects missing/invalid tokens with HTTP `401`.
- Local demo mode (`SURAKSHA_API_TOKEN` unset) returns `"local_demo"` explicitly.
