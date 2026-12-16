# Permission Review Checklist

Every `AcquisitionRecord` must pass `check_eligibility()` before transitioning to `APPROVED`:

1. **Source Ownership**: `source_ownership_verified == True`
2. **Access & Retention**: `access_permission == True` and `retention_permission == True`
3. **ML & Evaluation**: `ml_development_permission == True` and `annotation_eval_permission == True`
4. **Redistribution**: Tracked separately (`redistribution_permission`), never assumed from ML permission
5. **Participant Consent**: Required for staged/identifiable recordings; `consent_covers_research == True` and `consent_revoked == False`
6. **Retention Deadline**: Not expired relative to current UTC time
7. **Evidence & Reviewer**: `licence_id`, non-PII `evidence_ref`, and `reviewer_id` must be present

Unclear permission -> `QUARANTINED`. Revoked consent or expired deadline -> blocked immediately.
