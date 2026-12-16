# Test-Set Protection & Evaluation Input Validation

Implemented in `eval/freeze_registry.py` (`validate_evaluation_inputs()`).

- **Test-Set Lock**: Frozen datasets set `test_split_locked = True`; `validate_freeze_integrity()` fails if unlocked.
- **Pre-Evaluation Gate**: Fails closed (`MODEL_UNAVAILABLE`, `MISSING_MEDIA`, `INVALID_FREEZE`, `BLOCKED`) if model weights are missing, media is missing, manifest checksum mismatches, or any referenced clip has revoked/expired/withdrawn permission.
- **Versioning**: Any annotation correction or manifest change requires a new `dataset_version`.
