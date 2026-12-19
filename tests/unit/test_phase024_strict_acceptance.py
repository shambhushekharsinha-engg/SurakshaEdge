"""Phase 0.24 strict acceptance tests: router-level auth wiring & safety gates."""

from __future__ import annotations

from api.auth_guard import verify_deployment_token
from api.mission_control import router as mc_router
from api.video_upload import UrlValidateIn, api_validate_url, inspect_uploaded_bytes
from api.video_upload import router as video_router
from api.webcam import router as webcam_router


def test_all_live_ops_routers_enforce_verify_deployment_token():
    for r in (mc_router, webcam_router, video_router):
        deps = [d.dependency for d in r.dependencies]
        assert verify_deployment_token in deps


def test_ssrf_blocks_internal_destinations():
    for bad in (
        "http://localhost:8000/x",
        "http://127.0.0.1/x",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/video.mp4",
        "file:///etc/passwd",
    ):
        res = api_validate_url(UrlValidateIn(url=bad))
        assert res["allowed"] is False


def test_corrupt_upload_reports_corrupt_and_cleans_up():
    res = inspect_uploaded_bytes("corrupt.mp4", b"not-a-video")
    assert res["corrupt"] is True
    assert res["cleanup_verified"] is True
