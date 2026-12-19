# Dataset Split Report — SurakshaEdge

- **Split Policy**: Deterministic source-grouped `70/15/15` (train/validation/test) via `eval/split_dataset.py:assign_splits()`.
- **Current Approved Splits**: `BLOCKED_NO_APPROVED_MEDIA` (`0` / `75` minimum approved clips).
- **Leakage Audit**: No cross-split leakage (empty approved cohort).
- **Test-Set Lock**: Enforced via `eval/freeze_registry.py`.
