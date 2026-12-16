"""
SurakshaEdge — Dataset Integrity Validator (Phase 0.1)

Checks labels.csv and data/ directory for:
  - Missing media files
  - Invalid labels, tiers, splits, or timestamps
  - Duplicate clip_id entries
  - Source-video leakage across splits (dev / validation / test)
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Set

from surakshaedge.eval.metrics import SUPPORTED_TIERS

VALID_SPLITS = ("dev", "validation", "test")
REQUIRED_DATA_DIRS = ("raw", "processed", "annotations", "metadata", "splits")


def ensure_dataset_layout(data_root: str = "data") -> List[str]:
    """Ensure intended dataset subdirectories exist; return list of directory paths."""
    root = Path(data_root)
    created = []
    for sub in REQUIRED_DATA_DIRS:
        d = root / sub
        d.mkdir(parents=True, exist_ok=True)
        created.append(str(d))
    return created


def validate_dataset(
    labels_path: str = "eval/labels.csv",
    clips_dir: str = "data/clips",
) -> Dict[str, Any]:
    """Validate dataset manifest and return structured integrity report."""
    errors: List[str] = []
    warnings: List[str] = []
    p = Path(labels_path)
    if not p.exists():
        return {"valid": False, "errors": [f"Labels file not found: {labels_path}"], "warnings": [], "row_count": 0}

    seen_clips: Set[str] = set()
    source_splits: Dict[str, Set[str]] = {}
    rows: List[Dict[str, str]] = []

    with open(p, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            rows.append(row)
            cid = (row.get("clip_id") or "").strip()
            if not cid:
                errors.append(f"Row {idx}: missing clip_id")
                continue
            if cid in seen_clips:
                errors.append(f"Row {idx}: duplicate clip_id '{cid}'")
            seen_clips.add(cid)

            tier = (row.get("expected_tier") or "").strip()
            if tier not in SUPPORTED_TIERS:
                errors.append(f"Row {idx} ({cid}): invalid expected_tier '{tier}'")

            split = (row.get("split") or "").strip()
            if split not in VALID_SPLITS:
                errors.append(f"Row {idx} ({cid}): invalid split '{split}'")

            try:
                t_start = float(row.get("onset_s") or row.get("event_start") or 0.0)
                t_end = float(row.get("end_s") or row.get("event_end") or 0.0)
                if t_start < 0 or t_end < t_start:
                    errors.append(f"Row {idx} ({cid}): invalid timestamps start={t_start}, end={t_end}")
            except ValueError:
                errors.append(f"Row {idx} ({cid}): non-numeric timestamps")

            src = (row.get("source_id") or "").strip()
            if src and split in VALID_SPLITS:
                source_splits.setdefault(src, set()).add(split)

            clip_file = Path(clips_dir) / f"{cid}.mp4"
            if not clip_file.exists():
                warnings.append(f"Row {idx} ({cid}): missing media file {clip_file}")

    for src, splits in source_splits.items():
        if len(splits) > 1:
            errors.append(f"Source leakage: source_id '{src}' appears in multiple splits {sorted(splits)}")

    return {
        "valid": len(errors) == 0,
        "row_count": len(rows),
        "errors": errors,
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser(description="Validate SurakshaEdge dataset integrity")
    ap.add_argument("--labels", default="eval/labels.csv")
    ap.add_argument("--clips-dir", default="data/clips")
    args = ap.parse_args()
    report = validate_dataset(args.labels, args.clips_dir)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)


if __name__ == "__main__":
    main()
