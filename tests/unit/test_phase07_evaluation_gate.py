"""Phase 0.7 Evaluation Gate tests (Path A vs Path B selection)."""

from __future__ import annotations

from datetime import datetime, timezone

from eval.acquisition import AcquisitionRecord, PermissionRecord, freeze_dataset
from eval.annotation_workflow import ClipAnnotationBundle, ModalityAnnotation
from eval.phase07_evaluation import select_execution_path


def _make_rec(cid: str, sid: str, **perm_kw) -> AcquisitionRecord:
    base = dict(
        source_ownership_verified=True,
        access_permission=True,
        ml_development_permission=True,
        retention_permission=True,
        annotation_eval_permission=True,
        licence_id="CC-BY-4.0",
        evidence_ref="ev-001",
        reviewer_id="rev_01",
    )
    base.update(perm_kw)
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
        permission=PermissionRecord(**base),
    )


def test_zero_approved_media_selects_path_b():
    res = select_execution_path([])
    assert res.path == "PATH_B"
    assert res.status == "BLOCKED_NO_APPROVED_MEDIA"


def test_fewer_than_75_selects_path_b():
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(10)]
    res = select_execution_path(recs)
    assert res.path == "PATH_B"
    assert res.status == "BLOCKED_INSUFFICIENT_APPROVED_DATA"


def test_exactly_75_passes_when_all_gates_valid():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(75)]
    freeze = freeze_dataset(recs, dataset_version="v0.7", now=now)
    res = select_execution_path(recs, freeze_record=freeze, model_available=True, now=now)
    assert res.path == "PATH_A"
    assert res.status == "READY"


def test_incomplete_annotation_blocks_evaluation():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(75)]
    freeze = freeze_dataset(recs, dataset_version="v0.7", now=now)
    b = ClipAnnotationBundle("c_0", "falls_collapse")
    b.add_annotation(ModalityAnnotation("c_0", "a1", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse"))
    res = select_execution_path(recs, freeze_record=freeze, annotation_bundles=[b], now=now)
    assert res.path == "PATH_B"
    assert res.status == "ANNOTATION_INCOMPLETE"


def test_missing_model_returns_model_unavailable():
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    recs = [_make_rec(f"c_{i}", f"s_{i}") for i in range(75)]
    freeze = freeze_dataset(recs, dataset_version="v0.7", now=now)
    res = select_execution_path(recs, freeze_record=freeze, model_available=False, now=now)
    assert res.path == "PATH_B"
    assert res.status == "MODEL_UNAVAILABLE"
