"""Offline/static tests for Phase 2.4B frontend runtime configuration."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_JS = ROOT / "dashboard" / "config.js"
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_config_js_has_required_contract():
    src = CONFIG_JS.read_text(encoding="utf-8")
    for token in (
        "API_BASE_URL",
        "WS_URL",
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
        "BACKEND_NOT_CONFIGURED",
        "INVALID_CONFIG",
        "LOCAL_DEFAULT",
        "resolveApiUrl",
        "resolveWsUrl",
        "SERVICE_ROLE",
    ):
        if token == "SERVICE_ROLE":
            assert token not in src.upper() or "NO SECRETS" in src.upper()
        else:
            assert token in src


def test_config_js_rejects_insecure_on_https():
    src = CONFIG_JS.read_text(encoding="utf-8")
    assert 'isHttpsPage ? ["https:"] : ["http:", "https:"]' in src
    assert 'isHttpsPage ? ["wss:"] : ["ws:", "wss:"]' in src


def test_index_html_loads_config_js():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert '<script src="/config.js"></script>' in html
