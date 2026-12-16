"""Phase 0.6B: Annotation independence, adjudication, and correction versioning tests."""

from __future__ import annotations

import pytest

from eval.annotation_workflow import ClipAnnotationBundle, ModalityAnnotation


def test_same_annotator_cannot_satisfy_two_reviewer_requirement():
    bundle = ClipAnnotationBundle(clip_id="c1", category="falls_collapse")
    ann = ModalityAnnotation("c1", "ann_01", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse")
    bundle.add_annotation(ann)
    with pytest.raises(ValueError, match="already annotated"):
        bundle.add_annotation(ann)


def test_independent_annotators_complete_review():
    bundle = ClipAnnotationBundle(clip_id="c1", category="falls_collapse")
    bundle.add_annotation(ModalityAnnotation("c1", "ann_01", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse"))
    bundle.add_annotation(ModalityAnnotation("c1", "ann_02", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse"))
    assert bundle.check_completeness()["complete"] is True


def test_uncertain_without_reason_fails_validation():
    with pytest.raises(ValueError, match="uncertainty_reason"):
        ModalityAnnotation("c1", "ann_01", "uncertain_visual", "silence", "NONE", "normal_walking_interaction")


def test_disagreement_preserves_originals_and_adjudicates():
    bundle = ClipAnnotationBundle(clip_id="c1", category="falls_collapse")
    a1 = ModalityAnnotation("c1", "ann_01", "fall_or_collapse", "scream_or_distress", "ALERT", "falls_collapse")
    a2 = ModalityAnnotation("c1", "ann_02", "fall_or_collapse", "silence", "ADVISORY", "falls_collapse")
    bundle.add_annotation(a1)
    bundle.add_annotation(a2)

    assert bundle.disagreement is not None
    assert bundle.check_completeness()["complete"] is False

    bundle.resolve_disagreement("rev_01", "fall_or_collapse", "silence", "ADVISORY", "No scream present")
    assert len(bundle.annotations) == 2
    assert bundle.annotations[0].incident_tier == "ALERT"
    assert bundle.annotations[1].incident_tier == "ADVISORY"
    assert bundle.check_completeness()["complete"] is True


def test_annotation_correction_creates_new_version_and_flags_new_freeze():
    bundle = ClipAnnotationBundle(clip_id="c1", category="sports_exercise")
    bundle.add_annotation(ModalityAnnotation("c1", "ann_01", "sports_exercise", "cheering", "NONE", "sports_exercise", annotation_version="v1"))
    corrected = bundle.apply_correction("rev_01", "sports_exercise", "shouting", "NONE", "Re-evaluated audio", "v2")
    assert corrected.annotation_version == "v2"
    assert bundle.requires_new_freeze is True
    assert len(bundle.correction_history) == 1
