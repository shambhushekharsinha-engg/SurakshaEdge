"""Phase 0.14 unit tests for optional Supervision and PyAV adapters."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from edge.pyav_adapter import inspect_media_pyav
from edge.supervision_adapter import PolygonZoneConfig, SupervisionAdapter


def test_supervision_adapter_annotates_and_handles_bad_detection():
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    adapter = SupervisionAdapter(
        zones=[PolygonZoneConfig(zone_id="z1", points=[(10, 10), (100, 10), (100, 100)])]
    )
    out = adapter.annotate_frame(
        frame,
        detections=[
            {"bbox": [20, 20, 80, 120], "track_id": 7, "label": "person"},
            {"bbox": "invalid-bbox"},  # Must not crash
        ],
        timestamp_label="2026-12-19T00:00:00Z",
        tier="ALERT",
    )
    assert out.shape == frame.shape
    assert adapter.backend in ("supervision", "opencv_fallback")


def test_pyav_adapter_handles_missing_and_corrupt_files(tmp_path: Path):
    missing = inspect_media_pyav(tmp_path / "does_not_exist.mp4")
    assert missing.corrupt is True
    assert missing.error == "file_not_found"

    bad = tmp_path / "corrupt.mp4"
    bad.write_bytes(b"not-a-valid-video")
    res = inspect_media_pyav(bad)
    assert res.corrupt is True
