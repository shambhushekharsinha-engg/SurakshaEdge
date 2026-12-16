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

from surakshaedge.eval.manifest import REVIEW_STATUSES, compute_sha256, load_manifest
from surakshaedge.eval.metrics import SUPPORTED_TIERS

VALID_SPLITS = ("dev", "validation", "test")
REQUIRED_DATA_DIRS = ("raw", "processed", "annotations", "metadata", "splits", "quarantine")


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


def validate_manifest(manifest_path: str, check_files: bool = True) -> Dict[str, Any]:
    """Validate governance manifest for approvals, licences, consent, duplicates, and checksums."""
    records = load_manifest(manifest_path)
    errors: List[str] = []
    warnings: List[str] = []
    seen_ids: Set[str] = set()
    seen_hashes: Set[str] = set()
    counts = {s: 0 for s in REVIEW_STATUSES}

    for idx, r in enumerate(records, start=2):
        if not r.clip_id:
            errors.append(f"Row {idx}: missing clip_id")
            continue
        if r.clip_id in seen_ids:
            errors.append(f"Row {idx} ({r.clip_id}): duplicate clip_id")
        seen_ids.add(r.clip_id)

        if r.review_status not in REVIEW_STATUSES:
            errors.append(f"Row {idx} ({r.clip_id}): invalid review_status '{r.review_status}'")
        else:
            counts[r.review_status] += 1

        if r.review_status == "APPROVED":
            if not r.source_id:
                errors.append(f"Row {idx} ({r.clip_id}): APPROVED record missing source_id")
            if not r.licence_name or not r.permission_evidence:
                errors.append(f"Row {idx} ({r.clip_id}): APPROVED record missing licence/permission evidence")
            if not r.consent_status:
                errors.append(f"Row {idx} ({r.clip_id}): APPROVED record missing consent_status")

        if r.checksum_sha256:
            if r.checksum_sha256 in seen_hashes:
                errors.append(f"Row {idx} ({r.clip_id}): duplicate checksum_sha256")
            seen_hashes.add(r.checksum_sha256)

        if check_files and r.review_status == "APPROVED" and r.local_media_path:
            mp = Path(r.local_media_path)
            if not mp.exists():
                errors.append(f"Row {idx} ({r.clip_id}): missing approved media {mp}")
            elif r.checksum_sha256 and compute_sha256(mp) != r.checksum_sha256:
                errors.append(f"Row {idx} ({r.clip_id}): checksum mismatch for {mp}")

    return {
        "valid": len(errors) == 0,
        "total_records": len(records),
        "approved_count": counts["APPROVED"],
        "quarantined_count": counts["QUARANTINED"],
        "unreviewed_count": counts["PENDING_REVIEW"],
        "rejected_count": counts["REJECTED"],
        "expired_count": counts["EXPIRED"],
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
