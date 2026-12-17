"""Phase 0.8 Media Intake tests."""

from __future__ import annotations

import hashlib
from pathlib import Path

from eval.media_intake import intake_local_media


def test_intake_computes_sha256_and_defaults_pending_review(tmp_path: Path):
    p = tmp_path / "sample.mp4"
    p.write_bytes(b"not-a-real-mp4-header")
    rec, intake = intake_local_media(
        p, "c1", "s1", "consented_staged_adult", "falls_collapse", "2026-12-16"
    )
    assert rec.status == "PENDING_REVIEW"
    assert intake.status == "PENDING_REVIEW"
    assert intake.sha256 == hashlib.sha256(b"not-a-real-mp4-header").hexdigest()
    assert intake.filename == "sample.mp4"
