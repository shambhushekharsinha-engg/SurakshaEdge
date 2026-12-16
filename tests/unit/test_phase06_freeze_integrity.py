"""Phase 0.6E & 0.6F: Dataset freeze integrity, test-set lock, and evaluation input validation tests."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from eval.acquisition import AcquisitionRecord, PermissionRecord, freeze_dataset
from eval.freeze_registry import (
    FreezeRegistry,
    validate_evaluation_inputs,
    validate_freeze_integrity,
)


def _make_rec(cid: str, sid: str) -> AcquisitionRecord:
    return AcquisitionRecord(
        clip_id=cid,
        source_id=sid,
        source_type="consented_staged_adult",
        category="falls_collapse",
        acquisition_date="2026-12-16",
        status="APPROVED",
        video_available=True,
        audio_available=True,
        annotation_complete=True,
        permission=PermissionRecord(
            source_ownership_verified=True,
            access_permission=True,
            ml_development_permission=True,
            retention_permission=True,
            annotation_eval_permission=True,
            licence_id="CC-BY-4.0",
            evidence_ref="ev-001",
            reviewer_id="rev_01",
        ),
    )


def test_freeze_reproducibility_and_immutability():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    f1 = freeze_dataset(recs, dataset_version="v1", seed=42, now=now)
    f2 = freeze_dataset(recs, dataset_version="v1", seed=42, now=now)
    assert f1["splits"] == f2["splits"]

    reg = FreezeRegistry()
    reg.register_freeze(f1)
    with pytest.raises(ValueError, match="already exists"):
        reg.register_freeze(f2)


def test_manifest_tampering_detected():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    f = freeze_dataset(recs, dataset_version="v1", now=now)
    f["manifest_sha256"] = "0" * 64
    res = validate_freeze_integrity(f, recs, now=now)
    assert res.valid is False
    assert res.status == "TAMPERED"


def test_source_group_leakage_rejected():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    f = freeze_dataset(recs, dataset_version="v1", now=now)
    # Force leakage by putting c_0 in both train and test
    f["splits"]["test"].append(f["splits"]["train"][0])
    res = validate_freeze_integrity(f, recs, now=now)
    assert res.valid is False
    assert any(r.startswith("source_group_leakage:") for r in res.blocking_reasons)


def test_evaluation_input_validation_checks_model_and_media():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(80)]
    f = freeze_dataset(recs, dataset_version="v1", now=now)

    res_nomodel = validate_evaluation_inputs(f, recs, model_available=False, now=now)
    assert res_nomodel.valid is False
    assert res_nomodel.status == "MODEL_UNAVAILABLE"

    res_ok = validate_evaluation_inputs(f, recs, split_name="validation", model_available=True, now=now)
    assert res_ok.valid is True
    assert res_ok.status == "READY"
