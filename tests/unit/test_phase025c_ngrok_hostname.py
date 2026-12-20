"""Offline tests for Phase 2.5C strict ngrok hostname validation."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_JS = ROOT / "dashboard" / "config.js"
INDEX_HTML = ROOT / "dashboard" / "index.html"


def test_config_js_uses_strict_hostname_validation():
    src = CONFIG_JS.read_text(encoding="utf-8")
    assert "function isValidNgrokDevUrl(value)" in src
    assert 'parsed.protocol !== "https:"' in src
    assert 'host === "ngrok-free.app"' in src
    assert 'host.endsWith(".ngrok-free.app")' in src
    assert 'host === "ngrok-free.dev"' in src
    assert 'host.endsWith(".ngrok-free.dev")' in src


def test_index_html_replaces_broad_substring_check():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "url.includes('ngrok')" not in html
    assert 'url.includes("ngrok")' not in html
    assert "cfg.isValidNgrokDevUrl(url)" in html
    assert html.count("ngrok-skip-browser-warning") == 1
