"""Phase 0.7: Real-World Baseline Evaluation & Multimodal Performance Measurement.

Supports two execution paths:
- PATH A (REAL_WORLD_BASELINE): Runs vision_only, audio_only, fusion, and multimodal
  evaluation on a valid, frozen >=75-clip approved dataset.
- PATH B (EVALUATION_READINESS): Runs readiness, cohort, model availability, and
  reproducibility checks while keeping real-world baseline metrics blocked (null).
"""

from __future__ import annotations

import hashlib
import platform
import subprocess
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from eval.acquisition import MIN_PILOT_CLIPS, AcquisitionRecord, check_eligibility
from eval.annotation_workflow import ClipAnnotationBundle
from eval.freeze_registry import validate_evaluation_inputs

EVALUATION_MODES = ("vision_only", "audio_only", "fusion", "multimodal")
TIERS = ("ALERT", "ADVISORY", "NONE")


@dataclass
class PathSelectionResult:
    """Result of Phase 0.7 Path A vs Path B gate."""

    path: str  # PATH_A | PATH_B
    status: str  # READY | BLOCKED_NO_APPROVED_MEDIA | BLOCKED_INSUFFICIENT_APPROVED_DATA | ...
    blocking_reasons: List[str] = field(default_factory=list)
    approved_eligible_count: int = 0
    min_required: int = MIN_PILOT_CLIPS


def select_execution_path(
    records: List[AcquisitionRecord],
    freeze_record: Optional[Dict[str, Any]] = None,
    annotation_bundles: Optional[List[ClipAnnotationBundle]] = None,
    manifest_path: Optional[Path] = None,
    model_available: bool = True,
    split_name: str = "test",
    now: Optional[datetime] = None,
) -> PathSelectionResult:
    """Determine whether PATH A (real-world baseline) or PATH B (readiness) is permitted."""
    if not records:
        return PathSelectionResult(
            path="PATH_B",
            status="BLOCKED_NO_APPROVED_MEDIA",
            blocking_reasons=["zero_approved_records"],
            approved_eligible_count=0,
        )

    eligible = [r for r in records if check_eligibility(r, now=now).eligible]
    if len(eligible) < MIN_PILOT_CLIPS:
        return PathSelectionResult(
            path="PATH_B",
            status="BLOCKED_INSUFFICIENT_APPROVED_DATA",
            blocking_reasons=[
                f"insufficient_approved_eligible_clips:{len(eligible)}<{MIN_PILOT_CLIPS}"
            ],
            approved_eligible_count=len(eligible),
        )

    if annotation_bundles is not None:
        incomplete = [
            b.clip_id for b in annotation_bundles if not b.check_completeness()["complete"]
        ]
        if incomplete:
            return PathSelectionResult(
                path="PATH_B",
                status="ANNOTATION_INCOMPLETE",
                blocking_reasons=[f"incomplete_annotations:{len(incomplete)}"],
                approved_eligible_count=len(eligible),
            )

    if freeze_record is None:
        return PathSelectionResult(
            path="PATH_B",
            status="INVALID_FREEZE",
            blocking_reasons=["missing_freeze_record"],
            approved_eligible_count=len(eligible),
        )

    eval_gate = validate_evaluation_inputs(
        freeze_record=freeze_record,
        current_records=records,
        split_name=split_name,
        manifest_path=manifest_path,
        model_available=model_available,
        now=now,
    )
    if not eval_gate.valid:
        return PathSelectionResult(
            path="PATH_B",
            status=eval_gate.status,
            blocking_reasons=eval_gate.blocking_reasons,
            approved_eligible_count=len(eligible),
        )

    return PathSelectionResult(
        path="PATH_A",
        status="READY",
        blocking_reasons=[],
        approved_eligible_count=len(eligible),
    )


def compute_three_tier_metrics(
    y_true: List[str],
    y_pred: List[str],
    observation_hours: float = 0.0,
    event_latencies_ms: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """Compute 3-tier confusion matrix, per-tier P/R/F1 (null on 0 denom), and operational metrics.

    UNCERTAIN ground-truth samples are excluded from P/R/F1 and counted separately.
    """
    matrix: Dict[str, Dict[str, int]] = {t: {p: 0 for p in TIERS} for t in TIERS}
    uncertain_excluded = 0
    inference_errors = 0

    for yt, yp in zip(y_true, y_pred):
        if yt == "UNCERTAIN":
            uncertain_excluded += 1
            continue
        if yp == "INFERENCE_ERROR":
            inference_errors += 1
            continue
        if yt in matrix and yp in matrix[yt]:
            matrix[yt][yp] += 1

    per_tier: Dict[str, Dict[str, Optional[float]]] = {}
    f1_vals: List[float] = []
    support_sum = 0
    weighted_f1_sum = 0.0

    for t in TIERS:
        tp = matrix[t][t]
        fp = sum(matrix[other][t] for other in TIERS if other != t)
        fn = sum(matrix[t][other] for other in TIERS if other != t)
        support = tp + fn
        prec = (tp / (tp + fp)) if (tp + fp) > 0 else None
        rec = (tp / (tp + fn)) if (tp + fn) > 0 else None
        f1 = (
            (2 * prec * rec / (prec + rec))
            if (prec is not None and rec is not None and (prec + rec) > 0)
            else None
        )
        per_tier[t] = {
            "precision": round(prec, 4) if prec is not None else None,
            "recall": round(rec, 4) if rec is not None else None,
            "f1": round(f1, 4) if f1 is not None else None,
            "support": support,
        }
        if f1 is not None:
            f1_vals.append(f1)
            weighted_f1_sum += f1 * support
            support_sum += support

    macro_f1 = round(sum(f1_vals) / len(f1_vals), 4) if f1_vals else None
    weighted_f1 = round(weighted_f1_sum / support_sum, 4) if support_sum > 0 else None

    false_alerts = matrix["NONE"]["ALERT"] + matrix["ADVISORY"]["ALERT"]
    false_alerts_per_hour = (
        round(false_alerts / observation_hours, 4) if observation_hours > 0 else None
    )

    lat_p50 = None
    if event_latencies_ms:
        s = sorted(event_latencies_ms)
        lat_p50 = round(s[len(s) // 2], 2)

    return {
        "sample_count": len(y_true),
        "uncertain_excluded": uncertain_excluded,
        "inference_errors": inference_errors,
        "confusion_matrix": matrix,
        "per_tier": per_tier,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "false_alerts": false_alerts,
        "observation_hours": observation_hours,
        "false_alerts_per_hour": false_alerts_per_hour,
        "event_latency_p50_ms": lat_p50,
    }


def build_reproducibility_metadata(
    dataset_version: str,
    manifest_sha256: str,
    freeze_sha256: str,
    mode: str,
    split_name: str,
    model_available: bool,
    audio_cnn_available: bool,
) -> Dict[str, Any]:
    """Generate sanitized reproducibility metadata for an evaluation run."""
    try:
        commit_sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        commit_sha = "unknown"

    return {
        "evaluation_run_id": str(uuid.uuid4()),
        "dataset_version": dataset_version,
        "manifest_sha256": manifest_sha256,
        "freeze_sha256": freeze_sha256,
        "code_commit_sha": commit_sha,
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "split_name": split_name,
        "model_available": model_available,
        "audio_mode": "trained_mfcc_cnn" if audio_cnn_available else "heuristic_energy_fallback",
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "metric_definitions_version": "0.7.0",
    }


def run_phase07_pipeline(
    records: List[AcquisitionRecord],
    freeze_record: Optional[Dict[str, Any]] = None,
    annotation_bundles: Optional[List[ClipAnnotationBundle]] = None,
    manifest_path: Optional[Path] = None,
    model_available: bool = True,
    audio_cnn_available: bool = False,
    split_name: str = "test",
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Execute Phase 0.7 Path A or Path B and return sanitized report bundle."""
    selection = select_execution_path(
        records=records,
        freeze_record=freeze_record,
        annotation_bundles=annotation_bundles,
        manifest_path=manifest_path,
        model_available=model_available,
        split_name=split_name,
        now=now,
    )

    ds_ver = (freeze_record or {}).get("dataset_version", "none")
    manifest_sha = (freeze_record or {}).get("manifest_sha256", "none")
    freeze_sha = hashlib.sha256(f"{ds_ver}:{manifest_sha}".encode("utf-8")).hexdigest()

    repro = build_reproducibility_metadata(
        dataset_version=ds_ver,
        manifest_sha256=manifest_sha,
        freeze_sha256=freeze_sha,
        mode="all_four_modes",
        split_name=split_name,
        model_available=model_available,
        audio_cnn_available=audio_cnn_available,
    )

    if selection.path == "PATH_B":
        mode_reports = {
            m: {
                "mode": m,
                "status": "NOT_RUN",
                "reason": selection.status,
                "blocking_reasons": selection.blocking_reasons,
                "metrics": None,
            }
            for m in EVALUATION_MODES
        }
        return {
            "path": "PATH_B",
            "status": selection.status,
            "real_world_baseline_status": (
                "BLOCKED_NO_APPROVED_MEDIA"
                if selection.approved_eligible_count == 0
                else "BLOCKED_INSUFFICIENT_APPROVED_DATA"
            ),
            "blocking_reasons": selection.blocking_reasons,
            "approved_eligible_count": selection.approved_eligible_count,
            "mode_reports": mode_reports,
            "fusion_multimodal_note": (
                "In the current architecture, fusion and multimodal evaluate the same "
                "temporal coincidence gate (edge/fusion.py) when both modalities are supplied."
            ),
            "reproducibility": repro,
        }

    # PATH A: Eligible frozen dataset >= 75 clips
    split_clips = (freeze_record or {}).get("splits", {}).get(split_name, [])
    return {
        "path": "PATH_A",
        "status": "READY",
        "real_world_baseline_status": "ELIGIBLE_FOR_EXECUTION",
        "approved_eligible_count": selection.approved_eligible_count,
        "cohort_clip_count": len(split_clips),
        "cohort_clip_ids": split_clips,
        "fusion_multimodal_note": (
            "In the current architecture, fusion and multimodal evaluate the same "
            "temporal coincidence gate (edge/fusion.py) when both modalities are supplied."
        ),
        "reproducibility": repro,
    }
