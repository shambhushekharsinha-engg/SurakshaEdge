# Duplicate Detection Protocol

Implemented in `eval/dataset_quality.py` (`detect_duplicates()`).

- **Exact Duplicates**: Detected reliably via SHA-256 checksums and duplicate `clip_id` checks.
- **Near-Duplicates**: Optional extensible heuristic cosine-similarity check on media fingerprints (`is_heuristic=True`, `requires_reviewer_confirmation=True`, `auto_delete=False`).
- **Privacy & Safety**: Runs locally with no external uploads and excludes private media paths from reports.
- **Limitation**: Near-duplicate detection is heuristic and requires human reviewer confirmation.
