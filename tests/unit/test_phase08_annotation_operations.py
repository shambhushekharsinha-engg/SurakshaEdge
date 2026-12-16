"""Phase 0.8 Annotation Operations tests."""

from __future__ import annotations

from eval.annotation_workflow import ClipAnnotationBundle, ModalityAnnotation


def test_annotation_operations_two_reviewers_and_versioned_correction():
    b = ClipAnnotationBundle("c1", "safe_staged_distress")
    b.add_annotation(ModalityAnnotation("c1", "ann_01", "physical_struggle", "scream_or_distress", "ALERT", "safe_staged_distress", annotation_version="v1"))
    b.add_annotation(ModalityAnnotation("c1", "ann_02", "physical_struggle", "scream_or_distress", "ALERT", "safe_staged_distress", annotation_version="v1"))
    assert b.check_completeness()["complete"] is True
    corr = b.apply_correction("rev_01", "physical_struggle", "shouting", "ADVISORY", "Clarified audio", "v2")
    assert corr.annotation_version == "v2"
    assert b.requires_new_freeze is True
