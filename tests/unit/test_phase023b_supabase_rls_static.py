"""Offline/static authorization and fail-closed RLS tests (Phase 2.3B)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException

from api.auth_guard import verify_deployment_token

MIGRATION_PATH = (
    Path(__file__).resolve().parents[2]
    / "supabase"
    / "migrations"
    / "001_initial_incidents.sql"
)


def test_migration_enables_rls_on_all_tables():
    sql = MIGRATION_PATH.read_text(encoding="utf-8")
    assert "ALTER TABLE public.incidents ENABLE ROW LEVEL SECURITY;" in sql
    assert "ALTER TABLE public.incident_transitions ENABLE ROW LEVEL SECURITY;" in sql


def test_migration_is_fail_closed_without_permissive_policies():
    lines = [
        line for line in MIGRATION_PATH.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("--")
    ]
    sql = "\n".join(lines).upper()
    assert "CREATE POLICY" not in sql
    assert "USING (TRUE)" not in sql
    assert "WITH CHECK (TRUE)" not in sql
    assert "GRANT ALL" not in sql
    assert "TO ANON" not in sql


def test_verify_deployment_token_rejects_missing_and_invalid(monkeypatch):
    monkeypatch.setenv("SURAKSHA_API_TOKEN", "test-secret-token")

    with pytest.raises(HTTPException) as missing:
        verify_deployment_token(authorization=None)
    assert missing.value.status_code == 401

    with pytest.raises(HTTPException) as invalid:
        verify_deployment_token(authorization="Bearer wrong-token")
    assert invalid.value.status_code == 401

    assert verify_deployment_token(authorization="Bearer test-secret-token") == "authenticated"
