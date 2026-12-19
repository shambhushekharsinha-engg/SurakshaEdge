"""Dedicated single-person fall-detection channel (independent of two-person struggle K_t).

Does NOT modify existing KinematicsEngine or FusionGate assault/struggle thresholds.
Uses torso orientation, bounding-box aspect ratio, and vertical drop with explicit
confidence and insufficient-evidence handling.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Sequence

# COCO-17 keypoint indices
_LEFT_SHOULDER = 5
_RIGHT_SHOULDER = 6
_LEFT_HIP = 11
_RIGHT_HIP = 12


@dataclass
class FallResult:
    """Structured output of the single-person fall detector."""

    state: str  # NORMAL | POTENTIAL_FALL | FALL_LIKE_PATTERN | LOW_POSTURE | INSUFFICIENT_EVIDENCE
    score: float  # [0.0, 1.0]
    confidence: float  # [0.0, 1.0]
    aspect_ratio: Optional[float] = None
    evidence: str = ""
    tier: str = "NONE"  # NONE | ADVISORY | UNCERTAIN


class SinglePersonFallDetector:
    """Stateful per-camera single-person fall detector."""

    def __init__(self, min_kp_conf: float = 0.35) -> None:
        self.min_kp_conf = min_kp_conf
        self._prev_hip_y: Optional[float] = None
        self._prev_ts_ns: Optional[int] = None
        self._horizontal_streak: int = 0

    def reset(self) -> None:
        self._prev_hip_y = None
        self._prev_ts_ns = None
        self._horizontal_streak = 0

    def evaluate_pose(
        self,
        bbox: Optional[Sequence[float]],
        keypoints: Optional[Sequence[Sequence[float]]],
        ts_ns: int,
    ) -> FallResult:
        """Evaluate a single person's bbox (x1,y1,x2,y2) and COCO-17 keypoints (x,y,conf)."""
        if bbox is None or len(bbox) != 4:
            return FallResult(
                state="INSUFFICIENT_EVIDENCE",
                score=0.0,
                confidence=0.0,
                evidence="missing_bbox",
                tier="UNCERTAIN",
            )

        x1, y1, x2, y2 = [float(v) for v in bbox]
        bw = max(1.0, x2 - x1)
        bh = max(1.0, y2 - y1)
        aspect_ratio = bw / bh  # > 1.0 means wider than tall (horizontal)

        kp_conf = 0.0
        hip_y: Optional[float] = None
        torso_dx = 0.0
        torso_dy = 0.0
        has_torso = False

        if keypoints is not None and len(keypoints) >= 13:
            ls, rs = keypoints[_LEFT_SHOULDER], keypoints[_RIGHT_SHOULDER]
            lh, rh = keypoints[_LEFT_HIP], keypoints[_RIGHT_HIP]
            confs = [float(ls[2]), float(rs[2]), float(lh[2]), float(rh[2])]
            kp_conf = sum(confs) / 4.0
            if kp_conf >= self.min_kp_conf:
                sh_x = 0.5 * (float(ls[0]) + float(rs[0]))
                sh_y = 0.5 * (float(ls[1]) + float(rs[1]))
                hp_x = 0.5 * (float(lh[0]) + float(rh[0]))
                hp_y = 0.5 * (float(lh[1]) + float(rh[1]))
                hip_y = hp_y
                torso_dx = abs(sh_x - hp_x)
                torso_dy = abs(sh_y - hp_y)
                has_torso = True

        if not has_torso:
            return FallResult(
                state="INSUFFICIENT_EVIDENCE",
                score=0.0,
                confidence=round(kp_conf, 3),
                aspect_ratio=round(aspect_ratio, 3),
                evidence="low_or_missing_torso_keypoints",
                tier="UNCERTAIN",
            )

        # Vertical downward velocity in normalized bbox-height units / sec
        drop_speed = 0.0
        if self._prev_hip_y is not None and self._prev_ts_ns is not None and ts_ns > self._prev_ts_ns:
            dt_s = (ts_ns - self._prev_ts_ns) / 1e9
            if dt_s > 0 and hip_y is not None:
                drop_speed = (hip_y - self._prev_hip_y) / (bh * dt_s)

        self._prev_hip_y = hip_y
        self._prev_ts_ns = ts_ns

        is_horizontal = aspect_ratio >= 1.15 or (torso_dx > torso_dy * 1.15)
        if is_horizontal:
            self._horizontal_streak += 1
        else:
            self._horizontal_streak = 0

        # Score combines posture horizontality and rapid downward drop
        posture_score = min(1.0, max(0.0, (aspect_ratio - 0.8) / 0.8))
        drop_score = min(1.0, max(0.0, drop_speed / 2.5))
        score = round(0.55 * posture_score + 0.45 * drop_score, 4)

        if is_horizontal and (drop_speed >= 1.0 or (self._horizontal_streak >= 3 and score >= 0.40)):
            state = "FALL_LIKE_PATTERN" if self._horizontal_streak >= 3 else "POTENTIAL_FALL"
            return FallResult(
                state=state,
                score=score,
                confidence=round(kp_conf, 3),
                aspect_ratio=round(aspect_ratio, 3),
                evidence=f"horizontal={is_horizontal},drop_speed={drop_speed:.2f},streak={self._horizontal_streak},score={score:.4f}",
                tier="ADVISORY",
            )

        if is_horizontal:
            return FallResult(
                state="LOW_POSTURE",
                score=score,
                confidence=round(kp_conf, 3),
                aspect_ratio=round(aspect_ratio, 3),
                evidence="horizontal_without_rapid_drop",
                tier="NONE",
            )

        return FallResult(
            state="NORMAL",
            score=score,
            confidence=round(kp_conf, 3),
            aspect_ratio=round(aspect_ratio, 3),
            evidence="upright_posture",
            tier="NONE",
        )


def serialize_fall_result(res: FallResult) -> Dict[str, Any]:
    return {
        "state": res.state,
        "score": res.score,
        "confidence": res.confidence,
        "aspect_ratio": res.aspect_ratio,
        "evidence": res.evidence,
        "tier": res.tier,
    }
