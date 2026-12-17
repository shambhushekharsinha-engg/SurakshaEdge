"""Phase 0.6C & 0.6D: Dataset Balance, Coverage Analysis & Duplicate Detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from eval.acquisition import AcquisitionRecord, build_seven_category_report
from eval.annotation_workflow import ClipAnnotationBundle


def analyze_dataset_quality(
    records: List[AcquisitionRecord],
    annotation_bundles: Optional[List[ClipAnnotationBundle]] = None,
    split_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute comprehensive dataset quality, balance, and coverage metrics."""
    cat_report = build_seven_category_report(records)
    total = len(records)
    warnings: List[str] = []

    status_counts: Dict[str, int] = {
        "APPROVED": 0,
        "PENDING_REVIEW": 0,
        "QUARANTINED": 0,
        "REJECTED": 0,
        "EXPIRED": 0,
    }
    source_counts: Dict[str, int] = {}
    for r in records:
        status_counts[r.status] = status_counts.get(r.status, 0) + 1
        source_counts[r.source_id] = source_counts.get(r.source_id, 0) + 1

    # Category warnings
    for cat, info in cat_report["categories"].items():
        if info["approved"] == 0:
            warnings.append(f"empty_category:{cat}")
        elif info["approved"] < max(1, int(info["target"] * 0.25)):
            warnings.append(f"severely_underrepresented_category:{cat}")
        if info["approved"] > 0 and info["both_modalities"] == 0:
            warnings.append(f"missing_both_modality_coverage:{cat}")

    # Source concentration warning (>30% from a single source when >=5 records)
    if total >= 5:
        for sid, cnt in source_counts.items():
            if cnt / total > 0.30:
                warnings.append(f"excessive_source_concentration:{sid}:{cnt}/{total}")

    # Annotation distributions
    visual_dist: Dict[str, int] = {}
    audio_dist: Dict[str, int] = {}
    incident_dist: Dict[str, int] = {}
    uncertain_count = 0
    unresolved_disagreements = 0
    complete_bundles = 0

    bundles = annotation_bundles or []
    for b in bundles:
        comp = b.check_completeness()
        if comp["complete"]:
            complete_bundles += 1
        if comp["has_unresolved_disagreement"]:
            unresolved_disagreements += 1
        if b.annotations:
            latest = b.annotations[-1]
            visual_dist[latest.visual_evidence] = visual_dist.get(latest.visual_evidence, 0) + 1
            audio_dist[latest.audio_evidence] = audio_dist.get(latest.audio_evidence, 0) + 1
            incident_dist[latest.incident_tier] = incident_dist.get(latest.incident_tier, 0) + 1
            if (
                latest.visual_evidence == "uncertain_visual"
                or latest.audio_evidence == "uncertain_audio"
                or latest.incident_tier == "UNCERTAIN"
            ):
                uncertain_count += 1

    if unresolved_disagreements > 0:
        warnings.append(f"unresolved_disagreements:{unresolved_disagreements}")
    if bundles and uncertain_count / len(bundles) > 0.25:
        warnings.append(f"excessive_uncertain_annotations:{uncertain_count}/{len(bundles)}")

    # Label imbalance check across incident tiers
    if len(incident_dist) >= 2:
        max_lbl = max(incident_dist.values())
        min_lbl = min(incident_dist.values())
        if min_lbl > 0 and max_lbl / min_lbl > 5.0:
            warnings.append("incident_label_imbalance_detected")

    # Split category distribution
    split_cat_dist: Dict[str, Dict[str, int]] = {}
    if split_result and "splits" in split_result:
        rec_map = {r.clip_id: r for r in records}
        for s_name, cids in split_result["splits"].items():
            dist: Dict[str, int] = {}
            for cid in cids:
                if cid in rec_map:
                    c = rec_map[cid].category
                    dist[c] = dist.get(c, 0) + 1
            split_cat_dist[s_name] = dist

    return {
        "total_records": total,
        "status_counts": status_counts,
        "category_report": cat_report,
        "source_group_distribution": source_counts,
        "annotation_summary": {
            "total_bundles": len(bundles),
            "complete_bundles": complete_bundles,
            "unresolved_disagreements": unresolved_disagreements,
            "uncertain_count": uncertain_count,
            "uncertain_pct": round((uncertain_count / len(bundles) * 100.0), 2) if bundles else 0.0,
            "visual_label_distribution": visual_dist,
            "audio_label_distribution": audio_dist,
            "incident_label_distribution": incident_dist,
        },
        "split_category_distribution": split_cat_dist,
        "warnings": warnings,
        "warning_count": len(warnings),
    }


@dataclass
class DuplicateCandidate:
    """Represents an exact or heuristic near-duplicate pair."""

    clip_id_a: str
    clip_id_b: str
    match_type: str  # exact_checksum | duplicate_clip_id | heuristic_near_duplicate
    similarity: float
    is_heuristic: bool
    requires_reviewer_confirmation: bool = True
    auto_delete: bool = False


@dataclass
class DuplicateAuditResult:
    """Sanitized duplicate audit result (no private media paths)."""

    exact_checksum_duplicates: List[DuplicateCandidate] = field(default_factory=list)
    duplicate_clip_ids: List[str] = field(default_factory=list)
    near_duplicate_candidates: List[DuplicateCandidate] = field(default_factory=list)
    limitations: str = (
        "Near-duplicate detection is heuristic and requires human reviewer confirmation; "
        "no files are automatically deleted or rejected."
    )


def detect_duplicates(
    entries: List[Dict[str, Any]],
    near_dup_threshold: float = 0.90,
) -> DuplicateAuditResult:
    """Detect exact checksum/ID duplicates and heuristic near-duplicates.

    Each entry may contain: clip_id, sha256, file_size, duration_seconds, fingerprint (optional list[float]).
    Private paths are never included in the returned audit.
    """
    seen_ids: set = set()
    dup_ids: List[str] = []
    sha_map: Dict[str, str] = {}
    exact_dups: List[DuplicateCandidate] = []
    near_dups: List[DuplicateCandidate] = []

    for e in entries:
        cid = str(e.get("clip_id", ""))
        if cid in seen_ids:
            dup_ids.append(cid)
        seen_ids.add(cid)

        sha = str(e.get("sha256", "")).strip()
        if sha:
            if sha in sha_map:
                exact_dups.append(
                    DuplicateCandidate(
                        clip_id_a=sha_map[sha],
                        clip_id_b=cid,
                        match_type="exact_checksum",
                        similarity=1.0,
                        is_heuristic=False,
                        requires_reviewer_confirmation=False,
                        auto_delete=False,
                    )
                )
            else:
                sha_map[sha] = cid

    # Heuristic near-duplicate check via cosine similarity of optional fingerprints
    fp_entries = [e for e in entries if isinstance(e.get("fingerprint"), (list, tuple)) and e["fingerprint"]]
    for i in range(len(fp_entries)):
        for j in range(i + 1, len(fp_entries)):
            a, b = fp_entries[i], fp_entries[j]
            if a.get("sha256") and a.get("sha256") == b.get("sha256"):
                continue
            va, vb = a["fingerprint"], b["fingerprint"]
            if len(va) != len(vb):
                continue
            dot = sum(x * y for x, y in zip(va, vb))
            na = sum(x * x for x in va) ** 0.5
            nb = sum(y * y for y in vb) ** 0.5
            sim = dot / (na * nb) if (na > 0 and nb > 0) else 0.0
            if sim >= near_dup_threshold:
                near_dups.append(
                    DuplicateCandidate(
                        clip_id_a=str(a.get("clip_id", "")),
                        clip_id_b=str(b.get("clip_id", "")),
                        match_type="heuristic_near_duplicate",
                        similarity=round(sim, 4),
                        is_heuristic=True,
                        requires_reviewer_confirmation=True,
                        auto_delete=False,
                    )
                )

    return DuplicateAuditResult(
        exact_checksum_duplicates=exact_dups,
        duplicate_clip_ids=dup_ids,
        near_duplicate_candidates=near_dups,
    )
