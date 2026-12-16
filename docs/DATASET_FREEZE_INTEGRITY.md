# Dataset Freeze Integrity

Implemented in `eval/freeze_registry.py` and `eval/acquisition.py`.

- **Immutability**: `FreezeRegistry.register_freeze()` rejects overwriting an existing `dataset_version`.
- **Integrity Validation**: `validate_freeze_integrity()` recalculates manifest SHA-256, rechecks `check_eligibility()` for every clip, checks for source-group leakage across splits, and verifies `test_split_locked == True`.
- **Revocation & Withdrawal**: `revoke_permission()` and `withdraw_consent()` quarantine the record, preserve audit history, and flag all referencing frozen versions as `INVALIDATED`.
- **Minimum Size**: Blocks below 75 approved eligible clips (`BLOCKED_INSUFFICIENT_APPROVED_DATA`).
