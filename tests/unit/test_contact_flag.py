"""Unit tests for the close-contact flag helper (Q_p)."""
from surakshaedge.edge.contact_flag import bbox_iou, contact_flag

A = (0, 0, 100, 200)


def test_iou_identical_boxes_is_one():
    assert bbox_iou(A, A) == 1.0


def test_iou_disjoint_boxes_is_zero():
    assert bbox_iou(A, (500, 500, 600, 700)) == 0.0


def test_standing_together_is_not_contact():
    # heavy overlap but not closing: two friends standing side by side
    assert contact_flag(A, (50, 0, 150, 200), 40.0, 40.0, 0.04, 80.0) == 0.0


def test_fast_closing_with_overlap_is_contact():
    # 10 px in 0.04 s with torso 80 px = 3.1 torso-lengths per second
    assert contact_flag(A, (50, 0, 150, 200), 50.0, 40.0, 0.04, 80.0) == 1.0


def test_fast_closing_without_overlap_is_not_contact():
    assert contact_flag(A, (400, 0, 500, 200), 450.0, 440.0, 0.04, 80.0) == 0.0


def test_bad_inputs_do_not_crash():
    assert contact_flag(A, A, 10.0, 5.0, 0.0, 80.0) == 0.0
    assert contact_flag(A, A, 10.0, 5.0, 0.04, 0.0) == 0.0


def test_closing_boundary():
    # exactly at 0.5 torso-lengths per second counts as contact
    assert contact_flag(A, (50, 0, 150, 200), 41.6, 40.0, 0.04, 80.0) == 1.0
