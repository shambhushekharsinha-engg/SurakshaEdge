# SurakshaEdge — Dataset Policy & Governance (Phase 0.2)

## 1. Permitted Data Sources
1. **Research Datasets** with verified usage permissions (e.g., RWF-2000, UCF-Crime, AudioSet, ESC-50 — subject to licence verification).
2. **Creator-Authorized Recordings** with explicit written permission.
3. **Consented Staged Recordings** involving consenting adults (`18+`) under safe choreography.

## 2. Permission & Quarantine Rules
- Publicly accessible videos are **not** automatically authorized for ML training, modification, or redistribution.
- Every source must record `licence_name`, `licence_url`, `permission_evidence`, `commercial_use_status`, and `review_status` (`PENDING_REVIEW`, `APPROVED`, `QUARANTINED`, `REJECTED`, `EXPIRED`).
- Any source with unclear permission is marked **`QUARANTINED`** and excluded from training and evaluation.
- Scraping websites, bypassing access controls, or bulk-downloading against platform terms is strictly prohibited.

## 3. Privacy, Retention & Access
- Raw media (`data/raw/`, `data/processed/`, `data/quarantine/`) and sensitive consent records (`data/metadata/*consent*`) must **never** be committed to Git.
- Personal-data minimization: store only `annotator_id` / performer codes, never real names or PII in public manifests.
- Retention: raw clips are deleted upon participant withdrawal or licence expiration (`EXPIRED`).
