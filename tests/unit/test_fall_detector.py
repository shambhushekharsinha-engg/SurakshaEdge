"""Unit tests for the dedicated single-person fall detector."""

from __future__ import annotations

from edge.fall_detector import SinglePersonFallDetector


def _kps(sh_x: float, sh_y: float, hp_x: float, hp_y: float, conf: float = 0.9):
    kps = [[0.0, 0.0, 0.0] for _ in range(17)]
    kps[5] = [sh_x - 5, sh_y, conf]
    kps[6] = [sh_x + 5, sh_y, conf]
    kps[11] = [hp_x - 5, hp_y, conf]
    kps[12] = [hp_x + 5, hp_y, conf]
    return kps


def test_upright_person_is_normal():
    det = SinglePersonFallDetector()
    res = det.evaluate_pose([100, 50, 160, 250], _kps(130, 80, 130, 160), ts_ns=0)
    assert res.state == "NORMAL"
    assert res.tier == "NONE"


def test_low_confidence_returns_insufficient_evidence_uncertain():
    det = SinglePersonFallDetector()
    res = det.evaluate_pose([100, 50, 160, 250], _kps(130, 80, 130, 160, conf=0.1), ts_ns=0)
    assert res.state == "INSUFFICIENT_EVIDENCE"
    assert res.tier == "UNCERTAIN"


def test_upright_to_horizontal_rapid_drop_triggers_potential_fall():
    det = SinglePersonFallDetector()
    det.evaluate_pose([100, 50, 160, 250], _kps(130, 80, 130, 160), ts_ns=0)
    res = det.evaluate_pose(
        [80, 200, 260, 260], _kps(100, 225, 220, 240), ts_ns=300_000_000
    )
    assert res.state in ("POTENTIAL_FALL", "FALL_LIKE_PATTERN")
    assert res.tier == "ADVISORY"


def test_slow_horizontal_low_posture_stays_none():
    det = SinglePersonFallDetector()
    det.evaluate_pose([80, 200, 260, 260], _kps(100, 225, 220, 225), ts_ns=0)
    res = det.evaluate_pose([80, 200, 260, 260], _kps(100, 225, 220, 225), ts_ns=1_000_000_000)
    assert res.state == "LOW_POSTURE"
    assert res.tier == "NONE"


def test_numpy_bbox_and_low_score_horizontal_streak_stays_low_posture():
    import numpy as np

    det = SinglePersonFallDetector()
    # Upright-ish bbox with horizontal torso (aspect_ratio=0.75 -> posture_score=0.0, drop_speed=0.0)
    bbox = np.array([100.0, 50.0, 190.0, 170.0], dtype=np.float32)
    kps = np.array(_kps(110, 110, 170, 110, conf=0.9), dtype=np.float32)
    res = None
    for i in range(4):
        res = det.evaluate_pose(bbox, kps, ts_ns=i * 333_000_000)
    assert res is not None
    assert res.state == "LOW_POSTURE"
    assert res.tier == "NONE"
