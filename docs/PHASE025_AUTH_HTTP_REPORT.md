# Phase 0.25 — Authentication HTTP Report

## HTTP Routers Tested (`test_deployment_auth_all_three_routers`)

With `SURAKSHA_API_TOKEN` set in deployment mode:

| Router / Endpoint | No Token | Invalid Token | Valid Token |
|---|---|---|---|
| `GET /api/webcam/status` | `401` | `401` | Permitted (not `401`) |
| `GET /api/mission-control/incidents` | `401` | `401` | Permitted (not `401`) |
| `POST /api/video/validate-url` | `401` | `401` | Permitted (not `401`) |

With `SURAKSHA_API_TOKEN` unset (local demo mode):
- `verify_deployment_token(None)` returns `"local_demo"`.

## WebSocket Routes Audit

- `/ws/alerts` (`api/main.py:124`) — does **NOT** currently enforce `verify_deployment_token`.
- `/stream/status` (`api/main.py:157`) — does **NOT** currently enforce `verify_deployment_token`.

These WebSocket routes should be gated before public deployment.
