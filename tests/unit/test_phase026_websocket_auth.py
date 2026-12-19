"""Phase 0.26 WebSocket authentication tests."""

from __future__ import annotations

import asyncio

import pytest

from api.auth_guard import verify_websocket_token


class _FakeWebSocket:
    def __init__(self, headers: dict | None = None, query_params: dict | None = None):
        self.headers = headers or {}
        self.query_params = query_params or {}
        self.closed_code = None
        self.closed_reason = None

    async def close(self, code: int = 1000, reason: str = "") -> None:
        self.closed_code = code
        self.closed_reason = reason


def test_ws_auth_local_demo_mode(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("SURAKSHA_API_TOKEN", raising=False)
    ws = _FakeWebSocket()
    res = asyncio.run(verify_websocket_token(ws))  # type: ignore[arg-type]
    assert res == "local_demo"
    assert ws.closed_code is None


def test_ws_auth_missing_token_closes_1008(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "s3cr3t")
    ws = _FakeWebSocket()
    res = asyncio.run(verify_websocket_token(ws))  # type: ignore[arg-type]
    assert res is None
    assert ws.closed_code == 1008


def test_ws_auth_invalid_token_closes_1008_without_leak(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "s3cr3t")
    ws = _FakeWebSocket(headers={"authorization": "Bearer wrong-token"})
    res = asyncio.run(verify_websocket_token(ws))  # type: ignore[arg-type]
    assert res is None
    assert ws.closed_code == 1008
    assert "s3cr3t" not in (ws.closed_reason or "")
    assert "wrong-token" not in (ws.closed_reason or "")


def test_ws_auth_valid_token_header_and_query(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "s3cr3t")
    ws_hdr = _FakeWebSocket(headers={"authorization": "Bearer s3cr3t"})
    assert asyncio.run(verify_websocket_token(ws_hdr)) == "authenticated"  # type: ignore[arg-type]
    ws_qry = _FakeWebSocket(query_params={"token": "s3cr3t"})
    assert asyncio.run(verify_websocket_token(ws_qry)) == "authenticated"  # type: ignore[arg-type]
