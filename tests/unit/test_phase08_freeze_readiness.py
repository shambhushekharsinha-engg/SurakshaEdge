"""Phase 0.8 Freeze Readiness tests."""

from __future__ import annotations

from eval.acquisition import freeze_dataset


def test_freeze_blocks_below_75():
    res = freeze_dataset([])
    assert res["status"] == "BLOCKED"
    assert res["min_required"] == 75
