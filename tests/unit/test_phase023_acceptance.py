"""Phase 0.23 functional acceptance integration tests."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi import HTTPException

from api.auth_guard import verify_deployment_token
from api.video_upload import UrlValidateIn, api_validate_url, inspect_uploaded_bytes


def test_auth_guard_local_demo_and_deployment_mode(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    assert verify_deployment_token(None) == "local_demo"

    monkeypatch.setenv("SURAKSHA_API_TOKEN", "s3cr3t-token")
    with pytest.raises(HTTPException) as exc1:
        verify_deployment_token(None)
    assert exc1.value.status_code == 401

    with pytest.raises(HTTPException) as exc2:
        verify_deployment_token("Bearer wrong-token")
    assert exc2.value.status_code == 401

    assert verify_deployment_token("Bearer s3cr3t-token") == "authenticated"


def test_real_video_upload_decodes_timestamps_and_cleans_up(tmp_path: Path):
    vid_path = tmp_path / "synthetic_test.mp4"
    writer = cv2.VideoWriter(
        str(vid_path), cv2.VideoWriter_fourcc(*"mp4v"), 15.0, (160, 120)
    )
    assert writer.isOpened()
    for _ in range(20):
        writer.write(np.zeros((120, 160, 3), dtype=np.uint8))
    writer.release()

    payload = vid_path.read_bytes()
    res = inspect_uploaded_bytes("synthetic_test.mp4", payload)
    assert res["corrupt"] is False
    assert res["video_available"] is True
    assert res["cleanup_verified"] is True
    assert res["frame_inspection"] is not None
    assert res["frame_inspection"]["sampled_frames"] >= 1
    assert "timestamp_ms" in res["frame_inspection"]["findings"][0]


def test_url_validation_ssrf_block():
    r = api_validate_url(UrlValidateIn(url="http://169.254.169.254/latest/meta-data/"))
    assert r["allowed"] is False
    assert r["classification"] == "blocked_ssrf"
