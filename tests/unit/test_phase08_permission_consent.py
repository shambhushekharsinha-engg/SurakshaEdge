"""Phase 0.8 Permission & Consent tests."""

from __future__ import annotations

import pytest

from eval.acquisition import AcquisitionRecord, PermissionRecord


def test_missing_permission_blocks_approval():
    rec = AcquisitionRecord(
        clip_id="c1",
        source_id="s1",
        source_type="consented_staged_adult",
        category="falls_collapse",
        acquisition_date="2026-12-16",
        status="PENDING_REVIEW",
        permission=PermissionRecord(ml_development_permission=False),
    )
    with pytest.raises(ValueError, match="eligibility checks failed"):
        rec.transition_to("APPROVED", reviewer_id="rev_01")
