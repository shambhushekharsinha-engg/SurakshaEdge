# Phase 0.14: Supervision Integration

Implemented in `edge/supervision_adapter.py` (`SupervisionAdapter`, `PolygonZoneConfig`).

- Accepts existing SurakshaEdge detection outputs (no second inference engine, no threshold or fusion changes).
- Draws bounding boxes, labels, optional tracking IDs, configurable polygon zones, and detection timestamps.
- Uses `supervision` when installed; falls back cleanly to OpenCV (`backend="opencv_fallback"`).
- Annotation/tracking errors are caught so incident detection is never interrupted.
