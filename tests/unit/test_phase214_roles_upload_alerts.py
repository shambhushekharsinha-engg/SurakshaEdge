"""Offline tests for Phase 2.14 User/Officer mode, alert prefs, and temp storage disclosure."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "dashboard" / "index.html"
MISSION_CONTROL = ROOT / "api" / "mission_control.py"


def test_role_mode_switcher_and_alert_modal_present():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert 'id="p214-mode-bar"' in html
    assert 'id="btn-mode-user"' in html
    assert 'id="btn-mode-officer"' in html
    assert 'id="user-alerts-modal"' in html
    assert "Amazon SES/SNS or Twilio" in html
    assert "Clear / Unsubscribe" in html


def test_temp_storage_disclosure_and_fit_map_present():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "p214-temp-disclosure" in html
    assert "cleanup_verified" in html
    assert "Fit Map" in html


def test_mission_control_reports_actual_os_temp_dir():
    src = MISSION_CONTROL.read_text(encoding="utf-8")
    assert '"temp_dir": str(Path(tempfile.gettempdir()))' in src
