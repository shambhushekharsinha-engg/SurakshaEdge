"""Phase 0.5 Independent Multimodal Annotation & Reviewer Resolution Workflow.

Enforces:
- Independent visual and audio evidence labelling (no cross-modal inference)
- Non-identifying internal annotator IDs, timestamps, and annotation versions
- Mandatory uncertainty_reason when any modality or tier is UNCERTAIN
- Two independent annotations required for critical incident categories
- Explicit reviewer resolution required on annotator disagreement
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

VISUAL_EVIDENCE_LABELS = (
    "fall_or_collapse",
    "physical_struggle",
    "unusual_movement",
    "normal_movement",
    "sports_exercise",
    "dancing_celebration",
    "crowd_interaction",
    "uncertain_visual",
)

AUDIO_EVIDENCE_LABELS = (
    "scream_or_distress",
    "shouting",
    "cheering",
    "speech",
    "environmental_noise",
    "music",
    "silence",
    "uncertain_audio",
)

INCIDENT_TIERS = ("ALERT", "ADVISORY", "NONE", "UNCERTAIN")

CRITICAL_CATEGORIES = ("falls_collapse", "safe_staged_distress")


@dataclass
class ModalityAnnotation:
    """Single annotator's independent multimodal assessment."""

    clip_id: str
    annotator_id: str  # Non-identifying internal ID (e.g., "ann_01")
    visual_evidence: str
    audio_evidence: str
    incident_tier: str
    category: str
    annotation_version: str = "ann-v0.5"
    annotated_at: str = ""
    uncertainty_reason: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.annotated_at:
            self.annotated_at = datetime.now(timezone.utc).isoformat()
        if self.visual_evidence not in VISUAL_EVIDENCE_LABELS:
            raise ValueError(f"Invalid visual_evidence: {self.visual_evidence}")
        if self.audio_evidence not in AUDIO_EVIDENCE_LABELS:
            raise ValueError(f"Invalid audio_evidence: {self.audio_evidence}")
        if self.incident_tier not in INCIDENT_TIERS:
            raise ValueError(f"Invalid incident_tier: {self.incident_tier}")
        if (
            self.visual_evidence == "uncertain_visual"
            or self.audio_evidence == "uncertain_audio"
            or self.incident_tier == "UNCERTAIN"
        ) and not self.uncertainty_reason.strip():
            raise ValueError(
                "uncertainty_reason is required when visual, audio, or tier is UNCERTAIN"
            )


@dataclass
class DisagreementRecord:
    """Tracks a disagreement between two independent annotators."""

    clip_id: str
    annotator_a_id: str
    annotator_b_id: str
    disagreed_fields: List[str]
    resolution_status: str = "UNRESOLVED"  # UNRESOLVED | RESOLVED
    resolved_by: str = ""
    resolved_at: str = ""
    final_visual_evidence: str = ""
    final_audio_evidence: str = ""
    final_incident_tier: str = ""
    resolution_notes: str = ""


@dataclass
class ClipAnnotationBundle:
    """Holds all annotations and reviewer resolution for a single clip."""

    clip_id: str
    category: str
    annotations: List[ModalityAnnotation] = field(default_factory=list)
    disagreement: Optional[DisagreementRecord] = None
    reviewer_approved: bool = False
    critical_categories: tuple[str, ...] = CRITICAL_CATEGORIES
    correction_history: List[Dict[str, Any]] = field(default_factory=list)
    requires_new_freeze: bool = False

    def add_annotation(self, ann: ModalityAnnotation) -> None:
        if ann.clip_id != self.clip_id:
            raise ValueError("Annotation clip_id does not match bundle clip_id")
        if any(a.annotator_id == ann.annotator_id for a in self.annotations):
            raise ValueError(
                f"Annotator {ann.annotator_id} has already annotated {self.clip_id}"
            )
        self.annotations.append(ann)
        if len(self.annotations) >= 2:
            self._evaluate_agreement()

    def _evaluate_agreement(self) -> None:
        a, b = self.annotations[0], self.annotations[1]
        diffs: List[str] = []
        if a.visual_evidence != b.visual_evidence:
            diffs.append("visual_evidence")
        if a.audio_evidence != b.audio_evidence:
            diffs.append("audio_evidence")
        if a.incident_tier != b.incident_tier:
            diffs.append("incident_tier")

        if diffs:
            self.disagreement = DisagreementRecord(
                clip_id=self.clip_id,
                annotator_a_id=a.annotator_id,
                annotator_b_id=b.annotator_id,
                disagreed_fields=diffs,
            )
            self.reviewer_approved = False
        else:
            self.disagreement = None

    def resolve_disagreement(
        self,
        reviewer_id: str,
        final_visual_evidence: str,
        final_audio_evidence: str,
        final_incident_tier: str,
        resolution_notes: str = "",
    ) -> None:
        if self.disagreement is None:
            raise ValueError("No disagreement to resolve")
        if final_visual_evidence not in VISUAL_EVIDENCE_LABELS:
            raise ValueError(f"Invalid visual_evidence: {final_visual_evidence}")
        if final_audio_evidence not in AUDIO_EVIDENCE_LABELS:
            raise ValueError(f"Invalid audio_evidence: {final_audio_evidence}")
        if final_incident_tier not in INCIDENT_TIERS:
            raise ValueError(f"Invalid incident_tier: {final_incident_tier}")

        self.disagreement.resolution_status = "RESOLVED"
        self.disagreement.resolved_by = reviewer_id
        self.disagreement.resolved_at = datetime.now(timezone.utc).isoformat()
        self.disagreement.final_visual_evidence = final_visual_evidence
        self.disagreement.final_audio_evidence = final_audio_evidence
        self.disagreement.final_incident_tier = final_incident_tier
        self.disagreement.resolution_notes = resolution_notes
        self.reviewer_approved = True

    def check_completeness(self) -> Dict[str, Any]:
        """Check whether the clip meets annotation completeness & review rules."""
        missing: List[str] = []
        required_count = 2 if self.category in self.critical_categories else 1
        if len(self.annotations) < required_count:
            missing.append(
                f"requires_{required_count}_independent_annotations_has_{len(self.annotations)}"
            )
        if self.disagreement is not None and self.disagreement.resolution_status != "RESOLVED":
            missing.append("unresolved_annotator_disagreement")
        return {
            "clip_id": self.clip_id,
            "complete": len(missing) == 0,
            "missing": missing,
            "annotation_count": len(self.annotations),
            "requires_two_reviewers": self.category in self.critical_categories,
            "has_unresolved_disagreement": (
                self.disagreement is not None
                and self.disagreement.resolution_status != "RESOLVED"
            ),
            "requires_new_freeze": self.requires_new_freeze,
        }

    def apply_correction(
        self,
        reviewer_id: str,
        corrected_visual_evidence: str,
        corrected_audio_evidence: str,
        corrected_incident_tier: str,
        reason: str,
        new_version: str,
        uncertainty_reason: str = "",
    ) -> ModalityAnnotation:
        """Record a versioned annotation correction while preserving prior versions."""
        if not reason.strip():
            raise ValueError("Correction reason is required")
        prior_versions = [a.annotation_version for a in self.annotations]
        corrected = ModalityAnnotation(
            clip_id=self.clip_id,
            annotator_id=reviewer_id,
            visual_evidence=corrected_visual_evidence,
            audio_evidence=corrected_audio_evidence,
            incident_tier=corrected_incident_tier,
            category=self.category,
            annotation_version=new_version,
            uncertainty_reason=uncertainty_reason,
            notes=f"correction:{reason}",
        )
        self.correction_history.append(
            {
                "reviewer_id": reviewer_id,
                "reason": reason,
                "prior_versions": prior_versions,
                "new_version": new_version,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        self.requires_new_freeze = True
        return corrected
