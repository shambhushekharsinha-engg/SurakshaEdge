"""
SurakshaEdge — Deterministic Source-Grouped Dataset Splitter (Phase 0.2)
Groups by source_id to prevent source/session leakage across train, validation, and test.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Sequence

from surakshaedge.eval.manifest import ManifestRecord, filter_approved


def assign_splits(
    records: Sequence[ManifestRecord],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
    dataset_version: str = "pilot-v0.2",
) -> Dict[str, Any]:
    """Deterministically assign APPROVED records to train/validation/test grouped by source_id."""
    approved = filter_approved(list(records))
    if not approved:
        return {
            "dataset_version": dataset_version,
            "seed": seed,
            "total_approved": 0,
            "splits": {"train": [], "validation": [], "test": []},
            "counts": {"train": 0, "validation": 0, "test": 0},
        }

    groups: Dict[str, List[ManifestRecord]] = {}
    for r in approved:
        key = r.source_id or r.clip_id
        groups.setdefault(key, []).append(r)

    keys = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(keys)

    n = len(keys)
    n_train = int(round(n * train_ratio))
    n_val = int(round(n * val_ratio))
    if n >= 3:
        n_train = max(1, min(n - 2, n_train))
        n_val = max(1, min(n - n_train - 1, n_val))

    split_map: Dict[str, List[str]] = {"train": [], "validation": [], "test": []}
    for idx, k in enumerate(keys):
        target = "train" if idx < n_train else ("validation" if idx < n_train + n_val else "test")
        for rec in groups[k]:
            split_map[target].append(rec.clip_id)

    return {
        "dataset_version": dataset_version,
        "seed": seed,
        "total_approved": len(approved),
        "source_groups": n,
        "splits": split_map,
        "counts": {k: len(v) for k, v in split_map.items()},
    }
