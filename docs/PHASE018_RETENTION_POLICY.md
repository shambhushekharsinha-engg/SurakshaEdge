# Phase 0.18: Retention Policy
- **Raw video / frames**: 0s persistent retention (volatile RAM only).
- **Uploaded video temp files**: Deleted immediately after inspection.
- **Incident records (`data/mission_control_incidents.db`)**: Persistent SQLite records; preserved across restarts.
