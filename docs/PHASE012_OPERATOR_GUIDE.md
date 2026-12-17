# Phase 0.12 Operator Guide

## Incident Lifecycle
- States: `NEW` -> `ACKNOWLEDGED` -> `INVESTIGATING` -> `RESOLVED` (plus `ESCALATED` and `FALSE_ALARM`).
- All transitions are validated server-side via `POST /api/mission-control/incidents/{id}/transition`.
- Activity history is append-only and persisted in SQLite (`data/mission_control_incidents.db`).
- **Access Control Limitation**: Local demonstration mode uses an unauthenticated local operator ID (`operator_local`) when `SURAKSHA_API_TOKEN` is not enforced on Mission Control routes.
