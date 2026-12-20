"""Offline tests for Phase 2.6A hybrid deployment configuration templates."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SYSTEMD_EX = ROOT / "deployment" / "aws" / "surakshaedge-api.service.example"
BACKEND_ENV_EX = ROOT / "deployment" / "aws" / "env.backend.example"
VERCEL_CFG_EX = ROOT / "deployment" / "aws" / "vercel-config.example.js"


def test_systemd_template_binds_loopback_only():
    text = SYSTEMD_EX.read_text(encoding="utf-8")
    assert "--host 127.0.0.1 --port 8000" in text
    assert "--host 0.0.0.0" not in text
    assert "EnvironmentFile=/etc/surakshaedge/env" in text


def test_backend_env_template_uses_placeholders_only():
    text = BACKEND_ENV_EX.read_text(encoding="utf-8")
    assert "https://surkashaedge.vercel.app" in text
    assert "NGROK_DEV_DOMAIN=<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>" in text
    assert "NGROK_AUTHTOKEN=<FROM_NGROK_DASHBOARD>" in text
    assert "SURAKSHA_API_TOKEN=<GENERATE_WITH_SECRETS_TOKEN_URLSAFE_32>" in text


def test_vercel_config_example_has_no_secrets():
    text = VERCEL_CFG_EX.read_text(encoding="utf-8")
    assert "SERVICE_ROLE" not in text.upper()
    assert "DATABASE_URL" not in text.upper()
    assert "NGROK_AUTHTOKEN" not in text.upper()
    assert "SURAKSHA_API_TOKEN" not in text.upper()
    assert "https://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>" in text
    assert "wss://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>" in text
