"""Offline tests for Phase 2.8 runtime truthfulness status strip."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_truth_strip_defaults_to_not_verified():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert 'id="p28-truth-strip"' in html
    assert "API: NOT VERIFIED" in html
    assert "MODEL: NOT VERIFIED" in html
    assert "WEBCAM AUDIO: VIDEO-ONLY (audio_available: false)" in html
    assert "INCIDENT STORE: SQLite local architecture" in html


def test_truth_strip_derives_status_from_actual_endpoints():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "apiFetch('/health')" in html
    assert "apiFetch('/api/webcam/status')" in html
    assert "MODEL: MODEL READY" in html
    assert "MODEL: MODEL UNAVAILABLE" in html
    assert "data.stats.model_available" in html
    assert "data.stats.audio_available" in html
