"""Unified frame-ingestion & alert/advisory engine for Webcam, Video URL, and Uploads.

Routes every frame source through the same preprocessing, inference, temporal
streak, cooldown/escalation, severity, and debug-telemetry contract.

Truthfulness guarantee:
- Never claims YOLOv8-Pose is active when it isn't.
- When `pose.is_available` is False:
  * If `use_motion_fallback=False`, returns `MODEL_UNAVAILABLE` truthfully.
  * If `use_motion_fallback=True`, runs an OpenCV frame-difference motion heuristic
    and explicitly tags `detection_mode="motion_heuristic_fallback"` and
    `model_available=False`, `fallback_active=True`.
"""

from __future__ import annotations

import collections
import logging
import math
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SensitivityConfig:
    """Thresholds and temporal gating parameters for one sensitivity preset."""

    name: str
    k_threshold: float
    advisory_k_threshold: float
    advisory_k_sustain_s: float
    s_threshold: float
    advisory_s_threshold: float
    advisory_s_sustain_s: float
    motion_advisory_threshold: float
    motion_alert_threshold: float
    streak_required: int
    cooldown_s: float
    advisory_cooldown_s: float
    gate_s: float = 1.5


SENSITIVITY_PRESETS: Dict[str, SensitivityConfig] = {
    "low": SensitivityConfig(
        name="low",
        k_threshold=0.68,
        advisory_k_threshold=0.68,
        advisory_k_sustain_s=0.8,
        s_threshold=0.78,
        advisory_s_threshold=0.85,
        advisory_s_sustain_s=0.6,
        motion_advisory_threshold=0.55,
        motion_alert_threshold=0.82,
        streak_required=3,
        cooldown_s=12.0,
        advisory_cooldown_s=10.0,
    ),
    "medium": SensitivityConfig(
        name="medium",
        k_threshold=0.55,
        advisory_k_threshold=0.52,
        advisory_k_sustain_s=0.5,
        s_threshold=0.65,
        advisory_s_threshold=0.70,
        advisory_s_sustain_s=0.4,
        motion_advisory_threshold=0.35,
        motion_alert_threshold=0.68,
        streak_required=2,
        cooldown_s=8.0,
        advisory_cooldown_s=6.0,
    ),
    "high": SensitivityConfig(
        name="high",
        k_threshold=0.40,
        advisory_k_threshold=0.36,
        advisory_k_sustain_s=0.25,
        s_threshold=0.50,
        advisory_s_threshold=0.55,
        advisory_s_sustain_s=0.25,
        motion_advisory_threshold=0.20,
        motion_alert_threshold=0.48,
        streak_required=2,
        cooldown_s=5.0,
        advisory_cooldown_s=4.0,
    ),
}


def resolve_sensitivity(
    sensitivity: str = "medium",
    k_threshold: Optional[float] = None,
    s_threshold: Optional[float] = None,
    cooldown_s: Optional[float] = None,
) -> SensitivityConfig:
    """Resolve a named sensitivity preset with optional explicit overrides."""
    base = SENSITIVITY_PRESETS.get((sensitivity or "medium").lower(), SENSITIVITY_PRESETS["medium"])
    k_val = base.k_threshold if k_threshold is None else max(0.05, min(0.99, float(k_threshold)))
    s_val = base.s_threshold if s_threshold is None else max(0.05, min(0.99, float(s_threshold)))
    cd_val = base.cooldown_s if cooldown_s is None else max(1.0, min(60.0, float(cooldown_s)))
    adv_k = min(base.advisory_k_threshold, max(0.05, k_val - 0.03))
    adv_s = min(base.advisory_s_threshold, max(0.05, s_val - 0.03))
    adv_cd = min(base.advisory_cooldown_s, cd_val)
    return SensitivityConfig(
        name=base.name,
        k_threshold=round(k_val, 3),
        advisory_k_threshold=round(adv_k, 3),
        advisory_k_sustain_s=base.advisory_k_sustain_s,
        s_threshold=round(s_val, 3),
        advisory_s_threshold=round(adv_s, 3),
        advisory_s_sustain_s=base.advisory_s_sustain_s,
        motion_advisory_threshold=base.motion_advisory_threshold,
        motion_alert_threshold=base.motion_alert_threshold,
        streak_required=base.streak_required,
        cooldown_s=round(cd_val, 2),
        advisory_cooldown_s=round(adv_cd, 2),
        gate_s=base.gate_s,
    )


def _clamp01(value: float) -> float:
    if not math.isfinite(value):
        return 0.0
    return max(0.0, min(1.0, float(value)))


def _compute_fps(timestamps: Deque[float]) -> float:
    if len(timestamps) < 2:
        return 0.0
    span = timestamps[-1] - timestamps[0]
    if span <= 0:
        return 0.0
    return round((len(timestamps) - 1) / span, 2)


@dataclass
class MotionMetrics:
    """Output of volatile-RAM frame-difference motion heuristic."""

    motion_score: float = 0.0
    area_ratio: float = 0.0
    burst_score: float = 0.0
    top_bbox: Optional[List[float]] = None


def compute_motion_metrics(
    frame: Any,
    prev_gray: Any,
    prev_score: float = 0.0,
) -> Tuple[MotionMetrics, Any]:
    """Compute motion score [0, 1], active area ratio, and largest contour bbox.

    Pure volatile RAM (OpenCV grayscale blur + absdiff). Never writes to disk.
    """
    import cv2
    import numpy as np

    h, w = frame.shape[:2]
    # Downscale for consistent speed & noise robustness across webcam/video sizes
    target_w = 320
    if w > target_w:
        scale = target_w / float(w)
        small = cv2.resize(frame, (target_w, max(1, int(h * scale))))
    else:
        scale = 1.0
        small = frame

    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (9, 9), 0)

    if prev_gray is None or prev_gray.shape != gray.shape:
        return MotionMetrics(), gray

    diff = cv2.absdiff(prev_gray, gray)
    _, thresh = cv2.threshold(diff, 22, 255, cv2.THRESH_BINARY)
    thresh = cv2.dilate(thresh, None, iterations=2)

    nonzero = int(np.count_nonzero(thresh))
    total = max(1, thresh.size)
    area_ratio = nonzero / float(total)
    mean_intensity = float(np.mean(diff)) / 255.0

    # Largest moving contour (in original frame coords)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    top_bbox: Optional[List[float]] = None
    if contours:
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) > 80:
            x, y, cw, ch = cv2.boundingRect(largest)
            inv = 1.0 / max(1e-6, scale)
            top_bbox = [
                round(x * inv, 1),
                round(y * inv, 1),
                round((x + cw) * inv, 1),
                round((y + ch) * inv, 1),
            ]

    # Combine area coverage + intensity delta for responsive heuristic scoring
    raw_score = 0.65 * min(1.0, area_ratio / 0.28) + 0.35 * min(1.0, mean_intensity / 0.16)
    motion_score = _clamp01(raw_score)
    burst_score = _clamp01(max(0.0, motion_score - prev_score) * 2.5)
    return (
        MotionMetrics(
            motion_score=round(motion_score, 4),
            area_ratio=round(area_ratio, 4),
            burst_score=round(burst_score, 4),
            top_bbox=top_bbox,
        ),
        gray,
    )


def _severity_for(tier: str, k_score: float, s_score: float, motion_score: float, escalated: bool) -> str:
    if tier == "ALERT":
        if escalated or s_score >= 0.80 or k_score >= 0.80 or motion_score >= 0.85:
            return "CRITICAL"
        return "HIGH"
    if tier == "ADVISORY":
        return "MEDIUM"
    if k_score >= 0.30 or motion_score >= 0.15 or s_score >= 0.40:
        return "LOW"
    return "NONE"


@dataclass
class _SourceState:
    camera_id: str
    prev_gray: Any = None
    prev_motion_score: float = 0.0
    motion_streak: int = 0
    vision_streak: int = 0
    audio_streak: int = 0
    frame_index: int = 0
    last_alert_mono: float = 0.0
    last_advisory_mono: float = 0.0
    last_alert_utc: Optional[str] = None
    last_advisory_utc: Optional[str] = None
    last_inference_utc: Optional[str] = None
    input_ts: Deque[float] = field(default_factory=lambda: collections.deque(maxlen=60))
    processed_ts: Deque[float] = field(default_factory=lambda: collections.deque(maxlen=60))
    latencies_ms: Deque[float] = field(default_factory=lambda: collections.deque(maxlen=120))
    fall_detector: Any = None
    last_telemetry: Dict[str, Any] = field(default_factory=dict)


class LiveDetectionEngine:
    """Unified stateful engine processing frames from webcam, video URL, or upload."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sources: Dict[str, _SourceState] = {}
        self._default_sensitivity: str = "medium"
        self._default_cooldown_s: Optional[float] = None
        self._default_k_threshold: Optional[float] = None
        self._default_s_threshold: Optional[float] = None

    def configure(
        self,
        sensitivity: Optional[str] = None,
        k_threshold: Optional[float] = None,
        s_threshold: Optional[float] = None,
        cooldown_s: Optional[float] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if sensitivity is not None and sensitivity.lower() in SENSITIVITY_PRESETS:
                self._default_sensitivity = sensitivity.lower()
            if k_threshold is not None:
                self._default_k_threshold = max(0.05, min(0.99, float(k_threshold)))
            if s_threshold is not None:
                self._default_s_threshold = max(0.05, min(0.99, float(s_threshold)))
            if cooldown_s is not None:
                self._default_cooldown_s = max(1.0, min(60.0, float(cooldown_s)))
            cfg = resolve_sensitivity(
                self._default_sensitivity,
                self._default_k_threshold,
                self._default_s_threshold,
                self._default_cooldown_s,
            )
        return self._cfg_to_dict(cfg)

    def get_config(self) -> Dict[str, Any]:
        with self._lock:
            cfg = resolve_sensitivity(
                self._default_sensitivity,
                self._default_k_threshold,
                self._default_s_threshold,
                self._default_cooldown_s,
            )
        return self._cfg_to_dict(cfg)

    @staticmethod
    def _cfg_to_dict(cfg: SensitivityConfig) -> Dict[str, Any]:
        return {
            "sensitivity": cfg.name,
            "k_threshold": cfg.k_threshold,
            "advisory_k_threshold": cfg.advisory_k_threshold,
            "advisory_k_sustain_s": cfg.advisory_k_sustain_s,
            "s_threshold": cfg.s_threshold,
            "advisory_s_threshold": cfg.advisory_s_threshold,
            "advisory_s_sustain_s": cfg.advisory_s_sustain_s,
            "motion_advisory_threshold": cfg.motion_advisory_threshold,
            "motion_alert_threshold": cfg.motion_alert_threshold,
            "streak_required": cfg.streak_required,
            "cooldown_s": cfg.cooldown_s,
            "advisory_cooldown_s": cfg.advisory_cooldown_s,
            "gate_s": cfg.gate_s,
        }

    def reset_source(self, camera_id: Optional[str] = None) -> None:
        with self._lock:
            if camera_id is None:
                self._sources.clear()
            else:
                self._sources.pop(camera_id, None)

    def get_telemetry(self, camera_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            if camera_id is not None:
                st = self._sources.get(camera_id)
                return dict(st.last_telemetry) if st else {}
            return {
                cid: dict(st.last_telemetry)
                for cid, st in self._sources.items()
                if st.last_telemetry
            }

    def _get_state(self, camera_id: str) -> _SourceState:
        with self._lock:
            st = self._sources.get(camera_id)
            if st is None:
                st = _SourceState(camera_id=camera_id)
                self._sources[camera_id] = st
            return st

    def _ensure_fall_detector(self, st: _SourceState) -> Any:
        if st.fall_detector is None:
            try:
                from edge.fall_detector import SinglePersonFallDetector

                st.fall_detector = SinglePersonFallDetector()
            except Exception as exc:
                logger.warning("Fall detector unavailable: %s", exc)
        return st.fall_detector

    def _apply_cooldown(
        self,
        st: _SourceState,
        raw_tier: str,
        now_mono: float,
        ts_utc: str,
        cfg: SensitivityConfig,
    ) -> Tuple[str, bool, bool, float]:
        """Apply separate ALERT and ADVISORY cooldowns; ALERT escalates over ADVISORY.

        Returns (emitted_tier, suppressed_by_cooldown, escalated, remaining_s).
        """
        alert_rem = max(0.0, (st.last_alert_mono + cfg.cooldown_s) - now_mono) if st.last_alert_mono > 0 else 0.0
        adv_rem = (
            max(0.0, (st.last_advisory_mono + cfg.advisory_cooldown_s) - now_mono)
            if st.last_advisory_mono > 0
            else 0.0
        )

        if raw_tier == "ALERT":
            if alert_rem > 0.0:
                return "NONE", True, False, round(alert_rem, 2)
            escalated = adv_rem > 0.0
            st.last_alert_mono = now_mono
            st.last_alert_utc = ts_utc
            return "ALERT", False, escalated, round(cfg.cooldown_s, 2)

        if raw_tier == "ADVISORY":
            if alert_rem > 0.0:
                return "NONE", True, False, round(alert_rem, 2)
            if adv_rem > 0.0:
                return "NONE", True, False, round(adv_rem, 2)
            st.last_advisory_mono = now_mono
            st.last_advisory_utc = ts_utc
            return "ADVISORY", False, False, round(cfg.advisory_cooldown_s, 2)

        return "NONE", False, False, round(max(alert_rem, adv_rem), 2)

    def process_frame(
        self,
        frame: Any,
        *,
        camera_id: str,
        source_type: str = "webcam",
        pose: Any = None,
        kin: Any = None,
        fusion: Any = None,
        audio_score: float = 0.0,
        audio_mode: str = "none",
        use_motion_fallback: bool = True,
        sensitivity: Optional[str] = None,
        k_threshold: Optional[float] = None,
        s_threshold: Optional[float] = None,
        cooldown_s: Optional[float] = None,
        ts_ns: Optional[int] = None,
        model_available: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Run unified inference, streak, cooldown, and telemetry on one BGR frame."""
        t0 = time.perf_counter()
        now_mono = time.monotonic()
        if ts_ns is None:
            ts_ns = time.monotonic_ns()
        ts_utc = datetime.now(timezone.utc).isoformat()

        with self._lock:
            cfg = resolve_sensitivity(
                sensitivity or self._default_sensitivity,
                k_threshold if k_threshold is not None else self._default_k_threshold,
                s_threshold if s_threshold is not None else self._default_s_threshold,
                cooldown_s if cooldown_s is not None else self._default_cooldown_s,
            )

        st = self._get_state(camera_id)
        st.frame_index += 1
        st.input_ts.append(now_mono)
        fps_in = _compute_fps(st.input_ts)

        s_score = _clamp01(float(audio_score))
        audio_available = bool(s_score > 0.0 or audio_mode in ("client_rms", "mfcc_cnn", "energy_fallback", "external_score"))

        if model_available is None:
            if pose is None:
                model_available = False
            elif hasattr(pose, "is_available"):
                model_available = bool(pose.is_available)
            else:
                model_available = getattr(pose, "_model", None) is not None

        # Always refuse silently claiming safe when model is absent and fallback disabled
        if not model_available and not use_motion_fallback:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            st.last_inference_utc = ts_utc
            telemetry = {
                "fps_in": fps_in,
                "fps_processed": _compute_fps(st.processed_ts),
                "latency_ms": latency_ms,
                "last_inference_utc": ts_utc,
                "frame_index": st.frame_index,
                "source_type": source_type,
                "detection_mode": "model_unavailable",
                "model_available": False,
                "fallback_active": False,
                "sensitivity": cfg.name,
                "raw_scores": {"K_t": None, "S_t": round(s_score, 4)},
                "top_detections": [],
                "active_thresholds": self._cfg_to_dict(cfg),
                "streak": {"vision": 0, "motion": 0, "audio": 0, "required": cfg.streak_required},
                "cooldown": {
                    "active": False,
                    "remaining_s": 0.0,
                    "last_alert_utc": st.last_alert_utc,
                    "last_advisory_utc": st.last_advisory_utc,
                },
                "error": "Pose model unavailable and motion fallback disabled.",
            }
            st.last_telemetry = telemetry
            return {
                "camera_id": camera_id,
                "source_type": source_type,
                "status": "MODEL_UNAVAILABLE",
                "tier": "MODEL_UNAVAILABLE",
                "raw_tier": "MODEL_UNAVAILABLE",
                "severity": "NONE",
                "model_available": False,
                "fallback_active": False,
                "detection_mode": "model_unavailable",
                "error": "Pose model is unavailable; refusing to report a safe result.",
                "k_score": None,
                "s_score": round(s_score, 4),
                "motion_score": None,
                "persons_detected": 0,
                "bboxes": [],
                "audio_available": bool(s_score > 0.0),
                "audio_mode": audio_mode,
                "reason": "Pose model unavailable",
                "suppressed_by_cooldown": False,
                "cooldown_remaining_s": 0.0,
                "latency_ms": latency_ms,
                "timestamp_utc": ts_utc,
                "telemetry": telemetry,
                "privacy_note": "volatile_ram_only",
            }

        k_score = 0.0
        v_w = 0.0
        a_j = 0.0
        q_p = 0.0
        motion_score = 0.0
        motion_area = 0.0
        burst_score = 0.0
        fall_state = "NORMAL"
        fall_score = 0.0
        persons_detected = 0
        bboxes: List[List[float]] = []
        raw_tier = "NONE"
        reason = ""
        detection_mode = "yolov8_pose"
        fallback_active = False

        if s_score >= cfg.s_threshold:
            st.audio_streak += 1
        else:
            st.audio_streak = 0

        if model_available:
            # Primary pipeline: YOLOv8-Pose + Kinematics + SinglePersonFallDetector + FusionGate
            poses = pose.predict(frame, ts_ns)
            persons_detected = len(poses) if poses else 0
            for p in poses or []:
                box = getattr(p, "bbox", None)
                if box is not None:
                    bboxes.append([round(float(x), 1) for x in box[:4]])

            k_res = kin.update(poses, ts_ns) if (kin is not None and poses) else None
            if k_res is not None:
                k_score = _clamp01(float(getattr(k_res, "K_t", getattr(k_res, "k_t", 0.0))))
                v_w = _clamp01(float(getattr(k_res, "V_w", 0.0)))
                a_j = _clamp01(float(getattr(k_res, "A_j", 0.0)))
                q_p = _clamp01(float(getattr(k_res, "Q_p", 0.0)))

            # Single-person fall check (addresses single-person Q_p=0 cap)
            fall_det = self._ensure_fall_detector(st)
            if fall_det is not None and poses:
                lead = poses[0]
                f_res = fall_det.evaluate_pose(
                    getattr(lead, "bbox", None),
                    getattr(lead, "keypoints", None),
                    ts_ns,
                )
                fall_state = f_res.state
                fall_score = _clamp01(float(f_res.score))

            if k_score >= cfg.k_threshold or fall_state in ("POTENTIAL_FALL", "FALL_LIKE_PATTERN"):
                st.vision_streak += 1
            else:
                st.vision_streak = 0

            # Keep FusionGate thresholds aligned with active sensitivity if configurable
            if fusion is not None:
                if hasattr(fusion, "advisory_k_threshold"):
                    fusion.advisory_k_threshold = cfg.advisory_k_threshold
                    fusion.advisory_k_sustain_s = cfg.advisory_k_sustain_s
                    fusion.advisory_s_threshold = cfg.advisory_s_threshold
                    fusion.advisory_s_sustain_s = cfg.advisory_s_sustain_s
                    fusion.cooldown_s = cfg.cooldown_s

                k_flag = bool(getattr(kin, "flag", False)) or (k_score >= cfg.k_threshold)
                s_flag = s_score >= cfg.s_threshold
                track_ids = [int(getattr(t, "track_id", -1)) for t in (poses or [])]
                decision = fusion.update(
                    k_flag=k_flag,
                    s_flag=s_flag,
                    K_t=k_score,
                    S_t=s_score,
                    ts_ns=ts_ns,
                    track_ids=track_ids,
                )
                raw_tier = decision.tier
                reason = getattr(decision, "reason", "") or ""
            else:
                if st.vision_streak >= cfg.streak_required and st.audio_streak >= 1:
                    raw_tier = "ALERT"
                    reason = f"Pose+Audio trigger: K={k_score:.2f} S={s_score:.2f}"
                elif st.vision_streak >= cfg.streak_required or k_score >= cfg.advisory_k_threshold:
                    raw_tier = "ADVISORY"
                    reason = f"Vision advisory: K={k_score:.2f}"

            # Promote single-person fall pattern to ADVISORY if FusionGate returned NONE
            if raw_tier == "NONE" and fall_state in ("FALL_LIKE_PATTERN", "POTENTIAL_FALL") and st.vision_streak >= cfg.streak_required:
                raw_tier = "ADVISORY"
                reason = f"Single-person fall heuristic: state={fall_state}, score={fall_score:.2f}"
        else:
            # Explicit heuristic motion fallback (volatile RAM, clearly labelled)
            detection_mode = "motion_heuristic_fallback"
            fallback_active = True
            metrics, gray = compute_motion_metrics(frame, st.prev_gray, st.prev_motion_score)
            st.prev_gray = gray
            st.prev_motion_score = metrics.motion_score
            motion_score = metrics.motion_score
            motion_area = metrics.area_ratio
            burst_score = metrics.burst_score
            # Mirror motion score into K_t display field for gauge compatibility while tagging fallback_active=True
            k_score = motion_score
            if metrics.top_bbox is not None:
                bboxes.append(metrics.top_bbox)

            if motion_score >= cfg.motion_advisory_threshold:
                st.motion_streak += 1
            else:
                st.motion_streak = 0

            # Trigger logic with temporal streak (prevents single-frame noise, fires promptly on real motion)
            if (
                (motion_score >= cfg.motion_alert_threshold and st.motion_streak >= cfg.streak_required)
                or (motion_score >= cfg.motion_advisory_threshold and s_score >= cfg.s_threshold)
            ):
                raw_tier = "ALERT"
                reason = (
                    f"Motion fallback ALERT ({cfg.name}): motion={motion_score:.2f}, "
                    f"burst={burst_score:.2f}, audio={s_score:.2f}, streak={st.motion_streak}"
                )
            elif (
                (motion_score >= cfg.motion_advisory_threshold and st.motion_streak >= cfg.streak_required)
                or (s_score >= cfg.advisory_s_threshold and st.audio_streak >= cfg.streak_required)
            ):
                raw_tier = "ADVISORY"
                if s_score >= cfg.advisory_s_threshold and motion_score < cfg.motion_advisory_threshold:
                    reason = (
                        f"Audio RMS ADVISORY ({cfg.name}): S={s_score:.2f}, "
                        f"streak={st.audio_streak} (client loudness, not ONNX scream)"
                    )
                else:
                    reason = (
                        f"Motion fallback ADVISORY ({cfg.name}): motion={motion_score:.2f}, "
                        f"area={motion_area:.2f}, streak={st.motion_streak}"
                    )

        emitted_tier, suppressed, escalated, cooldown_rem = self._apply_cooldown(
            st, raw_tier, now_mono, ts_utc, cfg
        )
        # Preserve raw_tier if FusionGate already triggered on pose mode
        if model_available and raw_tier in ("ALERT", "ADVISORY") and emitted_tier == "NONE" and not suppressed:
            emitted_tier = raw_tier

        severity = _severity_for(
            emitted_tier if emitted_tier != "NONE" else raw_tier,
            k_score,
            s_score,
            motion_score,
            escalated,
        )

        # Build sorted top detections list for debug telemetry
        detections = [
            {
                "label": "kinematic_distress_K_t" if model_available else "motion_activity_heuristic",
                "score": round(k_score if model_available else motion_score, 4),
                "threshold": cfg.k_threshold if model_available else cfg.motion_advisory_threshold,
                "triggered": (k_score >= cfg.k_threshold) if model_available else (motion_score >= cfg.motion_advisory_threshold),
            },
            {
                "label": "audio_distress_S_t" if audio_mode == "mfcc_cnn" else "audio_rms_level",
                "score": round(s_score, 4),
                "threshold": cfg.s_threshold,
                "triggered": s_score >= cfg.s_threshold,
            },
        ]
        if model_available:
            detections.extend([
                {"label": "wrist_speed_V_w", "score": round(v_w, 4), "threshold": 0.60, "triggered": v_w >= 0.60},
                {"label": "angular_vel_A_j", "score": round(a_j, 4), "threshold": 0.60, "triggered": a_j >= 0.60},
                {"label": "close_contact_Q_p", "score": round(q_p, 4), "threshold": 1.0, "triggered": q_p >= 1.0},
                {"label": f"fall_{fall_state.lower()}", "score": round(fall_score, 4), "threshold": 0.40, "triggered": fall_state in ("POTENTIAL_FALL", "FALL_LIKE_PATTERN")},
            ])
        else:
            detections.extend([
                {"label": "motion_area_ratio", "score": round(motion_area, 4), "threshold": 0.12, "triggered": motion_area >= 0.12},
                {"label": "motion_burst_delta", "score": round(burst_score, 4), "threshold": 0.35, "triggered": burst_score >= 0.35},
            ])
        detections.sort(key=lambda d: d["score"], reverse=True)

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        st.latencies_ms.append(latency_ms)
        st.processed_ts.append(time.monotonic())
        st.last_inference_utc = ts_utc

        telemetry = {
            "fps_in": fps_in,
            "fps_processed": _compute_fps(st.processed_ts),
            "latency_ms": latency_ms,
            "last_inference_utc": ts_utc,
            "frame_index": st.frame_index,
            "source_type": source_type,
            "detection_mode": detection_mode,
            "model_available": model_available,
            "fallback_active": fallback_active,
            "sensitivity": cfg.name,
            "raw_scores": {
                "K_t": round(k_score, 4),
                "V_w": round(v_w, 4),
                "A_j": round(a_j, 4),
                "Q_p": round(q_p, 4),
                "S_t": round(s_score, 4),
                "motion_score": round(motion_score, 4),
                "motion_area_ratio": round(motion_area, 4),
                "burst_score": round(burst_score, 4),
                "fall_score": round(fall_score, 4),
                "fall_state": fall_state,
                "persons_detected": persons_detected,
            },
            "top_detections": detections[:6],
            "active_thresholds": self._cfg_to_dict(cfg),
            "streak": {
                "vision": st.vision_streak,
                "motion": st.motion_streak,
                "audio": st.audio_streak,
                "required": cfg.streak_required,
            },
            "cooldown": {
                "active": cooldown_rem > 0.0,
                "remaining_s": cooldown_rem,
                "suppressed_this_frame": suppressed,
                "escalated": escalated,
                "last_alert_utc": st.last_alert_utc,
                "last_advisory_utc": st.last_advisory_utc,
            },
            "error": None,
        }
        st.last_telemetry = telemetry

        return {
            "camera_id": camera_id,
            "source_type": source_type,
            "status": "OK",
            "tier": emitted_tier,
            "raw_tier": raw_tier,
            "severity": severity,
            "model_available": model_available,
            "fallback_active": fallback_active,
            "detection_mode": detection_mode,
            "k_score": round(k_score, 4),
            "s_score": round(s_score, 4),
            "motion_score": round(motion_score, 4),
            "fall_state": fall_state,
            "fall_score": round(fall_score, 4),
            "persons_detected": persons_detected,
            "bboxes": bboxes,
            "audio_available": bool(s_score > 0.0),
            "audio_mode": audio_mode,
            "reason": reason,
            "suppressed_by_cooldown": suppressed,
            "escalated": escalated,
            "cooldown_remaining_s": cooldown_rem,
            "latency_ms": latency_ms,
            "timestamp_utc": ts_utc,
            "telemetry": telemetry,
            "privacy_note": "volatile_ram_only",
        }


# Process-wide singleton shared by webcam, video URL, and upload routes
default_live_engine = LiveDetectionEngine()
