"""Offline tests verifying all frontend API/WS calls use SURAKSHA_CONFIG (Phase 2.4C)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_no_raw_relative_backend_fetch_calls_remain():
    html = INDEX_HTML.read_text(encoding="utf-8")
    # Match fetch('/...') or fetch(`/...`) outside apiFetch definition
    raw_relative = re.findall(r"(?<!api)fetch\(\s*['\"`]/", html)
    assert raw_relative == [], f"Found unwired relative fetch() calls: {raw_relative}"


def test_apifetch_helper_uses_resolve_api_url():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "function apiFetch(path, opts)" in html
    assert "cfg.resolveApiUrl(path)" in html
    assert "BACKEND_NOT_CONFIGURED" in html


def test_websocket_uses_resolve_ws_url():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "cfg.resolveWsUrl('/ws/alerts')" in html
    assert "new WebSocket(url)" in html
    assert "${wsProto}//${location.host}/ws/alerts" not in html
