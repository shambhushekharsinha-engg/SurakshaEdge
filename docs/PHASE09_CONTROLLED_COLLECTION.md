# Phase 0.9: Controlled Data Collection Campaign

Implemented in `eval/demo_collection.py`.

## Data Tier Distinction
1. **Demo Smoke Tests (`DEMO_ONLY_NOT_VALIDATED`)**: Isolated in `DemoManifest`; never enters approved evaluation cohorts or dataset freezes.
2. **Approved Research Data (`APPROVED`)**: Requires verified licence, explicit ML-development permission, participant consent (where applicable), and human review.
3. **Evaluation Data**: Must belong to a frozen, checksum-verified >=75-clip dataset (`eval/freeze_registry.py`).

## 15-Sample Campaign Targets
- `falls_collapse`: 3
- `safe_staged_distress`: 2
- `sports_exercise`: 2
- `dancing_celebrations`: 1
- `crowd_shouting_cheering`: 2
- `normal_walking_interaction`: 2
- `environmental_challenges`: 3
