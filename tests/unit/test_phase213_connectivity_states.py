"""Offline tests for Phase 2.13 connectivity and loading-state recovery."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_stat_audio_badge_clears_loading_on_health_failure():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "document.getElementById('stat-audio-badge')" in html
    assert "Unavailable (backend disconnected)" in html


def test_mfcc_badge_does_not_claim_live_webcam_audio():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "MFCC-CNN ACTIVE" not in html
    assert "MFCC-CNN LOADED (no webcam audio)" in html
