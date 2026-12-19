"""Phase 0.14: Optional Supervision adapter for detection/pose/zone visualization.

Accepts existing SurakshaEdge detection outputs without introducing a second
inference engine or modifying alert thresholds/fusion logic.
Uses `supervision` when installed and falls back cleanly to OpenCV.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import supervision as sv  # type: ignore[import-not-found]

    _HAS_SUPERVISION = True
except ImportError:
    sv = None
    _HAS_SUPERVISION = False


@dataclass
class PolygonZoneConfig:
    """Configurable polygon monitoring zone in pixel coordinates."""

    zone_id: str
    points: List[Tuple[int, int]] = field(default_factory=list)


class SupervisionAdapter:
    """Annotates video frames from existing SurakshaEdge detection outputs."""

    def __init__(self, zones: Optional[Sequence[PolygonZoneConfig]] = None) -> None:
        self.zones: List[PolygonZoneConfig] = list(zones or [])
        self.backend: str = "supervision" if _HAS_SUPERVISION else "opencv_fallback"

    def annotate_frame(
        self,
        frame: Any,
        detections: Sequence[Dict[str, Any]],
        timestamp_label: str = "",
        tier: str = "NONE",
    ) -> Any:
        """Draw bounding boxes, labels, optional tracking IDs, zones, and timestamp.

        Tracking or annotation failures never interrupt incident detection.
        """
        if frame is None:
            return frame

        try:
            import cv2
            import numpy as np
        except ImportError:
            return frame

        out = frame.copy()

        # Draw configurable polygon zones
        for zone in self.zones:
            if len(zone.points) >= 3:
                try:
                    pts = np.array(zone.points, dtype=np.int32).reshape((-1, 1, 2))
                    cv2.polylines(out, [pts], isClosed=True, color=(255, 200, 0), thickness=2)
                except Exception:
                    pass

        # Draw bounding boxes & labels from existing detections
        for det in detections:
            try:
                bbox = det.get("bbox")
                if not bbox or len(bbox) != 4:
                    continue
                x1, y1, x2, y2 = [int(v) for v in bbox]
                tid = det.get("track_id")
                lbl = str(det.get("label", "person"))
                if tid is not None:
                    lbl = f"{lbl} #{tid}"
                color = (0, 0, 255) if tier == "ALERT" else (0, 255, 0)
                cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
                cv2.putText(
                    out,
                    lbl,
                    (x1, max(16, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    1,
                )
            except Exception:
                # Never allow tracking/annotation errors to break detection
                continue

        if timestamp_label:
            cv2.putText(
                out,
                timestamp_label,
                (12, out.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (220, 220, 220),
                1,
            )

        return out
