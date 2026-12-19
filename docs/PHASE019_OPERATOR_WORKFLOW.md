# Phase 0.19: Operator Workflow
1. Check `GET /api/mission-control/readiness` (`HEALTHY` / `BLOCKED_NO_APPROVED_MEDIA`).
2. Start Live Webcam or submit local upload / permitted URL.
3. Review explainable incidents in Mission Control and transition `NEW` -> `ACKNOWLEDGED` -> `INVESTIGATING` -> `RESOLVED`.
4. Verify storage transparency via `GET /api/mission-control/storage-audit`.
