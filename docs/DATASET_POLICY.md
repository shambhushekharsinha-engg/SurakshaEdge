# SurakshaEdge — Dataset Policy & Governance

## Intended Directory Structure
- `data/raw/`: Unprocessed consented recordings (excluded from Git).
- `data/processed/`: Extracted `16 kHz` mono audio or normalized clips (excluded from Git).
- `data/annotations/`: Label manifests (`eval/labels.csv`).
- `data/metadata/`: Consent IDs, camera/lighting metadata, and licence manifest.
- `data/splits/`: Frozen `dev` / `validation` / `test` split definitions.

## Privacy, Consent & Licensing Rules
1. Raw videos, private recordings, and consent forms must **never** be committed to Git.
2. Publicly accessible videos are **not** assumed licensed for ML training; a separate approval-controlled licence/permission manifest is required before training.
3. Staged recordings require written informed consent from adult participants (`18+`).
4. `source_id` must never span multiple splits (`dev`, `validation`, `test`).
