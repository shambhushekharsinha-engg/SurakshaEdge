# SurakshaEdge Open-Source Integration Architecture

This document defines the strict service boundaries required so that any future accepted open-source component strengthens SurakshaEdge without duplicating inference engines, incident databases, or governance controls.

## Core Invariants (Preserved Without Change)

1. **Vision Detection:** `edge/pose.py` (YOLOv8-Pose) remains the sole pose-estimation model.
2. **Audio Detection:** `edge/audio.py` remains the audio feature/event detector.
3. **Temporal Fusion:** `edge/fusion.py` preserves `ALERT` / `ADVISORY` / `UNCERTAIN` / `NONE` semantics and existing alert thresholds.
4. **Incident Persistence & Mission Control:** `api/store.py` and `api/mission_control.py` remain the single source of truth for incidents.
5. **Dataset Governance & Freeze Integrity:** `eval/` manifests, consent checks, freeze registries, and adjudication workflows remain authoritative.
6. **Privacy & Retention:** `edge/privacy.py` face-blurring and retention rules apply to all media entering external workflows.

## Target Service Boundaries

```text
[External Cameras / Uploads]
            │
            ▼
  edge/ingest.py  ◄── (Optional future adapter: PyAV stream inspection / PTS sync)
            │
     ┌──────┴────────┐
     ▼               ▼
edge/pose.py    edge/audio.py
     │               │
     └──────┬────────┘
            ▼
      edge/fusion.py  (ALERT / ADVISORY / UNCERTAIN / NONE)
            │
            ├──► edge/pipeline.py ◄── (Optional future overlay: Supervision annotators / zones)
            │
            ▼
   api/store.py + api/mission_control.py  (Single Incident DB)
            │
            ▼  (Consent-cleared & privacy-filtered export only)
  [External CVAT Service] ──► Staging JSON/CSV ──► Human Reviewer / Adjudication ──► eval/
            │
            ▼  (Offline read-only inspection in isolated venv)
  [Offline FiftyOne Dev Tool]  (Never mutates freeze registry or eval/labels.csv)
```

## Frigate Reference Patterns (No Code Embedded; Repo Not Yet Cloned)

- **Bounded frame queues:** Keep capture loops decoupled from inference (`edge/multi_camera_coordinator.py`) to avoid unbounded RAM growth under load.
- **Event lifecycle:** Mirror clean `start -> update -> end -> retain` transitions inside existing `api/store.py` schemas rather than running a parallel NVR database.
