# Open-Source Repository Integration Audit

**Project:** SurakshaEdge (`surakshaedge` v0.1.0, AGPL-3.0)
**Branch:** `feature/open-source-research-integration` (branched from `f38599c`)
**Audit Date:** 2026-12-19
**Python Environment:** Python 3.13.3 (Windows)

> **Environment Limitation Notice (Honest Disclosure):**
> Cloning from `github.com` into `../surakshaedge-research/` was **blocked** in this environment by SSL certificate interception:
> ```text
> fatal: unable to access 'https://github.com/roboflow/supervision.git/':
>   schannel: SEC_E_UNTRUSTED_ROOT (0x80090325) - The certificate chain was issued by an authority that is not trusted.
> ```
> Accordingly, **no upstream source tree was cloned or inspected line-by-line during this session**, and **no new packages were installed** (`supervision`, `av`, and `fiftyone` are all absent from the local Python environment). Commit hashes, last-commit dates, and exact transitive dependency pins are therefore marked `PENDING ONLINE AUDIT` rather than fabricated.
>
> All entries below are based on SurakshaEdge's verified local codebase (`pyproject.toml`, `requirements.txt`, `edge/`, `api/`), existing installed packages, and the stated integration constraints.

---

## Baseline Compatibility Snapshot (Verified Locally)

| Package / Tool | Local Version | Role in SurakshaEdge |
| --- | --- | --- |
| Python | 3.13.3 | Runtime (`requires-python = ">=3.10"`) |
| `opencv-python` (`cv2`) | 5.0.0 | Video capture & frame handling (edge-only) |
| `ultralytics` | 8.4.92 | YOLOv8-Pose inference (edge-only) |
| `torch` | 2.13.0+cpu | Inference backend (CPU) |
| `numpy` | 2.5.3 | Tensor / array ops |
| `scipy` | 1.18.1 | Signal processing |
| `librosa` | 0.11.0 | Audio feature extraction |
| `soundfile` | 0.13.1 | Audio I/O |
| `fastapi` | 0.141.1 | REST / WebSocket API |
| `uvicorn` | 0.52.4 | ASGI server |
| `pytest` | 9.1.1 | Test runner |
| `ruff` | installed | Linter (`E, F, W, I`) |
| `supervision` | NOT INSTALLED | Candidate library |
| `av` (PyAV) | NOT INSTALLED | Candidate library |
| `fiftyone` | NOT INSTALLED | Candidate library |

---

## 1. Roboflow Supervision (`https://github.com/roboflow/supervision`)

- **Classification:** Library (optional edge/visualization dependency)
- **License:** MIT (third-party notices: `PENDING ONLINE AUDIT`)
- **Last commit & maintenance activity:** `PENDING ONLINE AUDIT` (repo not cloned due to SSL block)
- **Python / Node compatibility:** Python library (no Node runtime required). Must verify wheel compatibility with `numpy==2.5.3`, `opencv-python==5.0.0`, and Python 3.13.3 before installing.
- **Dependencies:** Typically `numpy`, `opencv-python`, `matplotlib`, `pyyaml`, `scipy`, `pillow` (exact pins `PENDING ONLINE AUDIT`).
- **Hardware requirements:** CPU-only; no GPU required.
- **Security concerns:** Low surface area as an annotation/visualization library; avoid unpinned installs and review image/video I/O helpers.
- **Relevant SurakshaEdge integration targets:**
  - `edge/pose.py` / `edge/pipeline.py`: bounding-box, keypoint, label, and object-trace overlays.
  - Polygon zones & line-crossing utilities for perimeter monitoring (must not alter alert thresholds or replace YOLOv8-Pose).
  - Dataset format conversion utilities (offline only; never bypass `eval/` manifest or freeze checks).
- **Integration complexity:** Low (optional wrapper behind a feature flag).
- **Potential conflicts:** High risk of version constraint friction with `opencv-python==5.0.0` and `numpy==2.5.3`.
- **Decision:** **DEFERRED — PENDING ONLINE AUDIT & WHEEL CHECK** (candidate for optional edge-only integration).

---

## 2. PyAV (`https://github.com/PyAV-Org/PyAV`)

- **Classification:** Library (optional media inspection / decoding dependency)
- **License:** BSD-3-Clause (note: bundles/links FFmpeg — inspect LGPL vs GPL build flags in wheel notices; `PENDING ONLINE AUDIT`)
- **Last commit & maintenance activity:** `PENDING ONLINE AUDIT`
- **Python / Node compatibility:** Python C-extension wrapping FFmpeg; requires Python 3.13.3 binary wheels on Windows (source builds require FFmpeg dev headers).
- **Dependencies:** FFmpeg native libraries (bundled in binary wheels or linked dynamically).
- **Hardware requirements:** CPU-only (optional HW accel not required for SurakshaEdge).
- **Security concerns:** FFmpeg parser attack surface on untrusted uploaded videos; enforce strict size/duration/codec allowlists and decode inside bounded resource limits.
- **Relevant SurakshaEdge integration targets:**
  - `edge/ingest.py`: video decoding, frame timestamps (PTS/DTS), duration/resolution inspection, audio stream extraction.
  - `api/` upload inspection path: codec identification and A/V timestamp synchronization before ingestion.
- **Integration complexity:** Medium (native FFmpeg wheel sizing impacts `requirements.txt` cloud builds; keep edge/optional if cloud RAM is tight).
- **Potential conflicts:** FFmpeg license compliance if a GPL-enabled wheel is redistributed (SurakshaEdge is AGPL-3.0, which is compatible with GPLv3, but third-party notices must still be recorded).
- **Decision:** **DEFERRED — PENDING ONLINE AUDIT & BENCHMARK** (do not replace `edge/ingest.py` without measured decode/accuracy benefit).

---

## 3. CVAT (`https://github.com/cvat-ai/cvat`)

- **Classification:** Standalone web application / **external service**
- **License:** MIT (`PENDING ONLINE AUDIT` for sub-packages / third-party notices)
- **Last commit & maintenance activity:** `PENDING ONLINE AUDIT`
- **Python / Node compatibility:** Multi-container Docker stack (Django/Python backend, React/TypeScript frontend, PostgreSQL, Redis, OPA). Not embeddable as a Python dependency in SurakshaEdge.
- **Dependencies:** Docker Engine, PostgreSQL, Redis, Node.js (for UI builds).
- **Hardware requirements:** Dedicated host/container budget (significantly heavier than SurakshaEdge edge runtime).
- **Security concerns:** Must run behind authentication, network isolation, and RBAC; never expose raw consented media publicly; enforce data-retention and consent checks before uploading.
- **Relevant SurakshaEdge workflow:**
  - External human-in-the-loop annotation service.
  - Import only consent-cleared media.
  - Export annotations into a **staging** format mapped to SurakshaEdge categories (`ALERT` / `ADVISORY` / `UNCERTAIN` / `NONE`).
  - Independent reviewer adjudication mandatory for critical incidents.
  - **Never** auto-promote CVAT exports directly into `eval/labels.csv` or frozen evaluation splits.
- **Integration complexity:** Medium (REST client / import-export adapter only; keep CVAT out of the SurakshaEdge runtime process).
- **Potential conflicts:** Zero Python dependency conflict when run as an external service.
- **Decision:** **EXTERNAL SERVICE (DESIGN ONLY — NOT INSTALLED)**.

---

## 4. FiftyOne (`https://github.com/voxel51/fiftyone`)

- **Classification:** Standalone dataset curation tool / optional offline dev dependency
- **License:** Apache-2.0 (`PENDING ONLINE AUDIT` for bundled plugins / MongoDB binary)
- **Last commit & maintenance activity:** `PENDING ONLINE AUDIT`
- **Python / Node compatibility:** Python package with bundled MongoDB dependency (`fiftyone-db`) and web UI. Must verify Python 3.13.3 + `numpy==2.5.3` compatibility.
- **Dependencies:** Heavy (MongoDB binary, `mongoengine`, `strawberry-graphql`, `starlette`, `scikit-learn`, `pandas`, etc. — high risk of conflict with `fastapi==0.141.1` / `uvicorn==0.52.4`).
- **Hardware requirements:** Local workstation (RAM/disk for MongoDB + thumbnails).
- **Security concerns:** Local web app defaults to localhost; do not expose publicly; ensure raw/sensitive media stays outside git and cloud artifacts.
- **Relevant SurakshaEdge workflow:**
  - Offline dataset exploration, duplicate inspection, difficult-sample discovery, prediction vs ground-truth error analysis.
  - Existing SurakshaEdge manifest, freeze registry, and evaluation scripts remain authoritative.
- **Integration complexity:** Low (offline script) if isolated in a separate virtualenv; High if added to core `pyproject.toml`.
- **Potential conflicts:** **High** — `starlette` / `uvicorn` / `numpy` / `opencv` constraints commonly conflict with FastAPI cloud runtimes.
- **Decision:** **ISOLATED OFFLINE DEV TOOL ONLY (NOT IN CORE DEPENDENCIES)**.

---

## 5. Frigate (`https://github.com/blakeblackshear/frigate`)

- **Classification:** Standalone NVR application / **architecture reference only**
- **License:** MIT (`PENDING ONLINE AUDIT` for third-party notices)
- **Last commit & maintenance activity:** `PENDING ONLINE AUDIT`
- **Python / Node compatibility:** Dockerized multi-process NVR (Python, Go2RTC, FFmpeg, MQTT, React/TS UI).
- **Dependencies:** FFmpeg, MQTT broker, OpenCV, Go2RTC, Coral/ONNX/OpenVINO accelerators.
- **Hardware requirements:** Dedicated NVR host.
- **Security concerns:** Full NVR deployment adds RTSP/MQTT/web attack surface; unnecessary inside SurakshaEdge.
- **Relevant SurakshaEdge architecture patterns (reference only):**
  - Multi-camera frame pacing & resource-efficient capture loops (`edge/multi_camera_coordinator.py`).
  - Event lifecycle & retention pruning policies.
  - Decoupled live-stream handling without duplicating inference engines or incident databases.
- **Integration complexity:** High if embedded; Low as an architecture reference.
- **Potential conflicts:** Would duplicate `edge/ingest.py`, `edge/pipeline.py`, and `api/store.py` if integrated directly.
- **Decision:** **ARCHITECTURE REFERENCE ONLY (REJECTED AS DEPENDENCY)**.

---

## Summary Matrix

| Repository | Disposition | Added to `pyproject.toml`? | Cloned / Source-Inspected? |
| --- | --- | --- | --- |
| `roboflow/supervision` | Deferred optional library (edge viz/zones) | No | No (SSL blocked) |
| `PyAV-Org/PyAV` | Deferred optional library (media inspection) | No | No (SSL blocked) |
| `cvat-ai/cvat` | External annotation service (design only) | No | No (SSL blocked) |
| `voxel51/fiftyone` | Isolated offline dev tool only | No | No (SSL blocked) |
| `blakeblackshear/frigate` | Architecture reference only (rejected as dep) | No | No (SSL blocked) |
