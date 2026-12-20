"""Offline tests for Phase 2.5B ngrok Free domain and interstitial compatibility."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import app

ROOT = Path(__file__).resolve().parents[2]
NGROK_EXAMPLE = ROOT / "deployment" / "aws" / "ngrok.yml.example"
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_ngrok_example_uses_dev_domain_not_static():
    text = NGROK_EXAMPLE.read_text(encoding="utf-8")
    assert "${NGROK_DEV_DOMAIN}" in text
    assert "${NGROK_STATIC_DOMAIN}" not in text


def test_apifetch_sets_interstitial_header_centrally():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "headers.set('ngrok-skip-browser-warning', 'true')" in html
    assert html.count("ngrok-skip-browser-warning") == 1


def test_cors_preflight_allows_ngrok_header_and_auth():
    client = TestClient(app)
    resp = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:8000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization, ngrok-skip-browser-warning",
        },
    )
    assert resp.status_code == 200
    allowed = resp.headers.get("access-control-allow-headers", "").lower()
    assert "ngrok-skip-browser-warning" in allowed
    assert "authorization" in allowed
