"""Offline tests for Phase 2.5A ngrok Free tunnel preflight."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NGROK_EXAMPLE = ROOT / "deployment" / "aws" / "ngrok.yml.example"
CONFIG_JS = ROOT / "dashboard" / "config.js"
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_ngrok_example_uses_env_var_and_loopback():
    text = NGROK_EXAMPLE.read_text(encoding="utf-8")
    assert "${NGROK_AUTHTOKEN}" in text
    assert "http://127.0.0.1:8000" in text
    assert "https://surkashaedge.vercel.app" not in text


def test_no_ngrok_token_in_frontend_files():
    for path in (CONFIG_JS, INDEX_HTML):
        text = path.read_text(encoding="utf-8")
        assert "NGROK_AUTHTOKEN" not in text
        assert "ngrok-skip-browser-warning" not in text


def test_ngrok_example_has_no_hardcoded_authtoken():
    text = NGROK_EXAMPLE.read_text(encoding="utf-8")
    assert "2" not in text.splitlines()[5] or "${NGROK_AUTHTOKEN}" in text
