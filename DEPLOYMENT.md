# SurakshaEdge — Free Hosting Deployment Guide (Render)

SurakshaEdge is configured to run as a **single free Render web service** where FastAPI serves both the REST/WebSocket API and the responsive dashboard from the same origin.

## Blueprint (`render.yaml`)

The repository includes a ready-to-use `render.yaml`:

- **Service type**: `web` (`plan: free`)
- **Runtime**: Python `3.11.9`
- **Region**: `singapore`
- **Build command**: `pip install -r requirements.txt`
- **Start command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Health check**: `GET /health`

## Environment Variables

| Variable | Value / Source | Purpose |
| --- | --- | --- |
| `PYTHON_VERSION` | `3.11.9` | Pinned Python runtime |
| `SURAKSHA_API_TOKEN` | `demo-token` *(change for private use)* | API token for protected endpoints |
| `SURAKSHA_CONFIG` | `configs/demo.yaml` | Runtime configuration profile |
| `SURAKSHA_DEMO_MODE` | `"1"` | Enables demo mode defaults |
| `SURAKSHA_PRODUCTION` | `"false"` | Disables strict production-only guards for free demo |
| `SURAKSHA_KEY` | `generateValue: true` | Auto-generated secret key |

## Manual Deployment Steps

1. Push the desired branch to GitHub (do **not** commit secrets or local `.db` artifacts).
2. In the Render Dashboard, choose **New + → Blueprint** and connect the repository.
3. Render reads `render.yaml`, builds dependencies, and starts `uvicorn main:app --host 0.0.0.0 --port $PORT`.
4. Confirm readiness at `https://<your-service>.onrender.com/health`.

## Free-Tier Limitations

- **Memory limit (512 MB RAM)**: Running heavy local ML models (e.g., simultaneous YOLOv8n-pose + ONNX inference + large video streams) can approach the 512 MB ceiling. Keep `SURAKSHA_DEMO_MODE=1` on the free tier.
- **Cold-start sleep**: Render free web services spin down after ~15 minutes of inactivity and take 30–60 seconds to wake on the next request.
- **Ephemeral filesystem (SQLite)**: Local SQLite databases (such as `data/mission_control_incidents.db`) are reset on every redeploy or container restart. Do not rely on the free tier for durable incident history.
- **Live webcam audio**: The browser/MJPEG webcam stream endpoint is video-only (`audio_available: false`).
- **No automatic push/deploy**: Deployment is intentionally manual via Render Blueprint.
