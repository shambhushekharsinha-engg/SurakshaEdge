"""
SurakshaEdge — Phase 0.4 Approved Baseline Execution Gate
Enforces minimum approved pilot threshold (75 clips) before running real-media baselines.
Never substitutes synthetic results when approved media is missing or insufficient.
"""
from __future__ import annotations

import datetime as dt
import platform
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from surakshaedge.eval.manifest import compute_sha256, load_manifest
from surakshaedge.eval.pilot_ops import build_pilot_inventory
from surakshaedge.eval.run_eval import EvalRunner
from surakshaedge.eval.split_dataset import assign_splits
from surakshaedge.eval.validate_dataset import validate_manifest

MIN_PILOT_CLIPS = 75


def run_phase04_baseline(
    manifest_path: str,
    config_path: str = "configs/cpu.yaml",
    clips_dir: str = "data/clips",
    min_approved: int = MIN_PILOT_CLIPS,
    dataset_version: str = "pilot-v0.4",
    seed: int = 42,
) -> Dict[str, Any]:
    """Check approval/validation gate; run 4-modality baseline only if sufficient."""
    m_path = Path(manifest_path)
    manifest_sha = compute_sha256(m_path) if m_path.exists() else None
    records = load_manifest(manifest_path)
    validation = validate_manifest(manifest_path, check_files=True)
    inventory = build_pilot_inventory(records)
    splits = assign_splits(records, seed=seed, dataset_version=dataset_version)

    approved = inventory["total_approved"]
    env = {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
    }

    if approved == 0:
        return {
            "dataset_version": dataset_version,
            "manifest_checksum": manifest_sha,
            "config": config_path,
            "status": "BLOCKED",
            "reason": "0 approved clips available.",
            "environment": env,
            "inventory": inventory,
            "validation": validation,
            "splits": splits,
        }

    if not validation["valid"] or approved < min_approved:
        return {
            "dataset_version": dataset_version,
            "manifest_checksum": manifest_sha,
            "config": config_path,
            "status": "INSUFFICIENT_DATA",
            "reason": f"Approved clips ({approved}) below minimum ({min_approved}) or validation failed.",
            "environment": env,
            "inventory": inventory,
            "validation": validation,
            "splits": splits,
        }

    modalities: Dict[str, Any] = {}
    for mod in ("vision", "audio", "fusion", "multimodal"):
        runner = EvalRunner(config_path=config_path, split="test", clips_dir=clips_dir, modality=mod)
        modalities[mod] = runner.run()

    return {
        "dataset_version": dataset_version,
        "manifest_checksum": manifest_sha,
        "config": config_path,
        "status": "OK",
        "environment": env,
        "inventory": inventory,
        "validation": validation,
        "splits": splits,
        "modalities": modalities,
    }


def main(manifest_path: Optional[str] = None) -> int:
    res = run_phase04_baseline(manifest_path or "data/metadata/manifest.csv")
    return 0 if res["status"] == "OK" else 1
