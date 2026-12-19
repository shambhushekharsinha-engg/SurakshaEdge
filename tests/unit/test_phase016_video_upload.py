"""Phase 0.16 unit tests for local video upload inspection."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from api.video_upload import MAX_UPLOAD_BYTES, inspect_uploaded_bytes


def test_upload_rejects_unsupported_extension():
    with pytest.raises(HTTPException) as exc:
        inspect_uploaded_bytes("evil.exe", b"abc")
    assert exc.value.status_code == 400


def test_upload_rejects_empty_file():
    with pytest.raises(HTTPException) as exc:
        inspect_uploaded_bytes("empty.mp4", b"")
    assert exc.value.status_code == 400


def test_upload_rejects_oversized_file():
    with pytest.raises(HTTPException) as exc:
        inspect_uploaded_bytes("huge.mp4", b"a" * (MAX_UPLOAD_BYTES + 1))
    assert exc.value.status_code == 413


def test_upload_detects_corrupt_mp4_and_cleans_up():
    res = inspect_uploaded_bytes("../traversal/bad.mp4", b"not-a-valid-mp4")
    assert res["corrupt"] is True
    assert res["cleanup_verified"] is True
    assert res["extension"] == ".mp4"
