"""Unit tests for Phase 0.12+ real-time webcam endpoint."""

from __future__ import annotations

from api.webcam import WebcamFrameIn, analyze_webcam_frame


def test_webcam_invalid_base64_raises_http_400_or_501():
    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        analyze_webcam_frame(WebcamFrameIn(frame_b64="not-valid-image"))
    assert exc.value.status_code in (400, 501)


def test_webcam_stream_prevents_duplicate_session():
    import pytest
    from fastapi import HTTPException

    import api.webcam as webcam_mod

    with webcam_mod._stream_lock:
        webcam_mod._active_stream_camera = 0
    try:
        status = webcam_mod.webcam_status()
        assert status["active"] is True
        assert status["active_camera_index"] == 0
        with pytest.raises(HTTPException) as exc:
            webcam_mod.stream_local_webcam(camera=1)
        assert exc.value.status_code == 409
    finally:
        with webcam_mod._stream_lock:
            webcam_mod._active_stream_camera = None
