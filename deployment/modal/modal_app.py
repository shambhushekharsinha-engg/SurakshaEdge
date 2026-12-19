"""SurakshaEdge Modal Cloud Inference ASGI Wrapper (Phase 2.1).

Wraps the existing ``api.main:app`` without duplicating inference,
fusion, authentication, or Mission Control logic.

Safety defaults:
- CPU inference by default (set ``MODAL_GPU`` explicitly only after budget approval).
- Zero persistent storage of raw camera frames.
- Hard fail-closed readiness states:
  SERVICE_STARTING, SERVICE_READY, MODEL_LOADING, MODEL_READY,
  MODEL_UNAVAILABLE, INFERENCE_BUDGET_EXHAUSTED, SESSION_ACTIVE,
  SESSION_DISCONNECTED.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import modal

APP_NAME = "surakshaedge-inference"
REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = "/app/models"

# Default to CPU-only to preserve Modal Starter $30/month free credits.
_REQUESTED_GPU = os.getenv("MODAL_GPU", "").strip()
GPU_CONFIG: str | None = _REQUESTED_GPU if _REQUESTED_GPU and _REQUESTED_GPU.lower() != "none" else None

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libglib2.0-0", "libgl1")
    .pip_install_from_requirements(str(Path(__file__).with_name("requirements.txt")))
    .add_local_dir(str(REPO_ROOT / "api"), remote_path="/app/api")
    .add_local_dir(str(REPO_ROOT / "edge"), remote_path="/app/edge")
    .add_local_dir(str(REPO_ROOT / "models"), remote_path=MODEL_DIR)
)

app = modal.App(APP_NAME)


def get_cloud_readiness() -> dict[str, Any]:
    """Return explicit service, model, and budget readiness states."""
    if os.getenv("MODAL_BUDGET_EXHAUSTED", "0") == "1":
        return {
            "service_state": "SERVICE_READY",
            "model_state": "INFERENCE_BUDGET_EXHAUSTED",
            "inference_available": False,
            "audio_available": False,
            "live_fall_detector_integrated": False,
        }

    pose_path = Path(MODEL_DIR) / "yolov8n-pose.pt"
    audio_path = Path(MODEL_DIR) / "audio_cnn.onnx"
    pose_ok = pose_path.exists()
    audio_ok = audio_path.exists()

    return {
        "service_state": "SERVICE_READY",
        "model_state": "MODEL_READY" if pose_ok else "MODEL_UNAVAILABLE",
        "inference_available": pose_ok,
        "pose_model_present": pose_ok,
        "audio_model_present": audio_ok,
        "audio_available": False,  # Live webcam remains video-only
        "live_fall_detector_integrated": False,
        "compute_mode": f"GPU:{GPU_CONFIG}" if GPU_CONFIG else "CPU",
    }


@app.function(
    image=image,
    gpu=GPU_CONFIG,
    cpu=2.0,
    memory=2048,
    min_containers=0,  # Scale-to-zero to enforce zero idle spend
    max_containers=1,  # Hard concurrency cap for Starter free-credit budget
    timeout=300,
    scaledown_window=60,
)
@modal.asgi_app()
def fastapi_app():
    """Expose the existing SurakshaEdge FastAPI app over Modal ASGI."""
    import sys

    if "/app" not in sys.path:
        sys.path.insert(0, "/app")

    os.environ.setdefault("SURAKSHA_MODEL_DIR", MODEL_DIR)

    from fastapi.responses import JSONResponse

    from api.main import app as suraksha_app

    if not any(getattr(r, "path", None) == "/api/cloud/readiness" for r in suraksha_app.routes):

        @suraksha_app.get("/api/cloud/readiness")
        async def cloud_readiness():
            status = get_cloud_readiness()
            code = 200 if status["inference_available"] else 503
            return JSONResponse(content=status, status_code=code)

    return suraksha_app
