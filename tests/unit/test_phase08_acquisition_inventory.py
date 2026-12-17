"""Phase 0.8 Acquisition Inventory tests."""

from __future__ import annotations

from eval.acquisition import build_seven_category_report
from eval.media_intake import run_phase08_pipeline


def test_empty_inventory_reports_blocked_software_pass():
    res = run_phase08_pipeline([])
    assert res["final_status"] == "PHASE08_SOFTWARE_PASS_DATA_BLOCKED"
    assert res["evaluation"]["approved_eligible_count"] == 0
    rep = build_seven_category_report([])
    assert rep["total_shortage"] == 100
