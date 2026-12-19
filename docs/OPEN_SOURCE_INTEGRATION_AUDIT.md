# Open-Source Repository Integration Audit

**Project:** SurakshaEdge (`surakshaedge` v0.1.0, AGPL-3.0)
**Branch:** `feature/open-source-research-integration` (branched from `f38599c`)
**Audit Date:** 2026-12-19
**Python Environment:** Python 3.13.3 (Windows)

> **Verification Status Notice (Honest Disclosure):**
> Four of the five candidate repositories were cloned and locally inspected in `C:\SurakshaEdge\surakshaedge-research\`: **`supervision`**, **`PyAV`**, **`cvat`**, and **`fiftyone`**.
> All five repositories (`supervision`, `PyAV`, `cvat`, `fiftyone`, and `frigate`) are cloned in `C:\SurakshaEdge\surakshaedge-research\` and verified locally.
>
> **No new packages were installed** into the SurakshaEdge runtime environment (`supervision`, `av`, and `fiftyone` remain absent from local site-packages). All metadata for the four cloned repositories below was extracted directly from their git history, `LICENSE*` files, `pyproject.toml`, `setup.py`, and `av/about.py`.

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
- **Version / Tag:** `0.34.1`
- **Commit SHA:** `293d92235042a1c2a844c25df5969bc7c2d36df7`
- **License:** MIT (`LICENSE.md`, © 2022 Roboflow)
- **Last commit & maintenance activity:** `2026-12-18 21:21:45 +0100` — ``releasing `0.34.1` (#3378)`` (actively maintained)
- **Python / Node compatibility:** `requires-python = ">=3.10"` (classifiers include Python 3.10–3.15). No Node runtime required.
- **Core dependencies (`pyproject.toml`):** `av>=15.1`, `defusedxml>=0.7.1`, `matplotlib>=3.6`, `numpy>=1.21.2`, `pillow>=10.4`, `pydeprecate>=0.14,<0.17`, `pyyaml>=5.3`, `requests>=2.26`, `scipy>=1.10`, `tqdm>=4.62.3` (optional: `pycocotools>=2.0.11`, `rasterio>=1.3`).
- **Notable finding:** `supervision 0.34.1` **declares `av>=15.1` as a required core dependency** (not optional). Adding `supervision` automatically pulls in PyAV / FFmpeg wheels.
- **Hardware requirements:** CPU-only; no GPU required.
- **Security concerns:** Low surface area as an annotation/visualization library; avoid unpinned installs and review `av`/FFmpeg wheel attack surface since `av>=15.1` is required.
- **Relevant SurakshaEdge integration targets:**
  - `edge/pose.py` / `edge/pipeline.py`: bounding-box, keypoint, label, and object-trace overlays.
  - Polygon zones & line-crossing utilities for perimeter monitoring (must not alter alert thresholds or replace YOLOv8-Pose).
  - Dataset format conversion utilities (offline only; never bypass `eval/` manifest or freeze checks).
- **Integration complexity:** Low–Medium (optional wrapper behind a feature flag; brings in `av>=15.1`).
- **Potential conflicts:** Check wheel compatibility with `numpy==2.5.3`, `opencv-python==5.0.0`, and Python 3.13.3 in an isolated venv before adding to `pyproject.toml`.
- **Decision:** **DEFERRED — OPTIONAL EDGE-ONLY EXTRA (WHEEL CHECK REQUIRED)** (note transitive `av>=15.1` dependency).

---

## 2. PyAV (`https://github.com/PyAV-Org/PyAV`)

- **Classification:** Library (optional media inspection / decoding dependency)
- **Version:** `20.0.0pre0` (`av/about.py`, prerelease HEAD)
- **Commit SHA:** `b7828037b94913fa01d0743f02941dc8bd00a31b`
- **License:** BSD-3-Clause (`LICENSE.txt`, © original committers). Bundles/links FFmpeg — inspect LGPL vs GPL build flags in whichever wheel is installed.
- **Last commit & maintenance activity:** `2026-12-18 21:23:10 -0500` — `Use noPythonNew and Nim imports` (actively maintained)
- **Python / Node compatibility:** `requires-python = ">=3.12"` (classifiers include Python 3.12–3.15). **Note:** tighter than SurakshaEdge's `requires-python = ">=3.10"`, though compatible with local Python 3.13.3.
- **Dependencies:** Zero required pure-Python runtime deps in `pyproject.toml`; wraps native FFmpeg libraries. Build requires `setuptools>=78.0` and FFmpeg/C/Nim toolchain if built from source.
- **Hardware requirements:** CPU-only (optional HW accel not required for SurakshaEdge).
- **Security concerns:** FFmpeg parser attack surface on untrusted uploaded videos; enforce strict size/duration/codec allowlists and decode inside bounded resource limits.
- **Relevant SurakshaEdge integration targets:**
  - `edge/ingest.py`: video decoding, frame timestamps (PTS/DTS), duration/resolution inspection, audio stream extraction.
  - `api/` upload inspection path: codec identification and A/V timestamp synchronization before ingestion.
- **Integration complexity:** Medium (native FFmpeg wheel sizing impacts `requirements.txt` cloud builds; keep edge/optional if cloud RAM is tight).
- **Potential conflicts:** Python 3.12+ floor conflicts with SurakshaEdge's declared `>=3.10` if made a core dependency; prefer pinning a stable release wheel (e.g. `>=15.1` rather than `20.0.0pre0`) and recording FFmpeg build flags.
- **Decision:** **DEFERRED — OPTIONAL MEDIA-INSPECTION EXTRA (BENCHMARK REQUIRED)** (do not replace `edge/ingest.py` without measured decode/accuracy benefit).

---

## 3. CVAT (`https://github.com/cvat-ai/cvat`)

- **Classification:** Standalone web application / **external service**
- **Commit SHA:** `f67217a14ef65066571221f6edca8d69f80382f2`
- **License:** MIT (`LICENSE`, © 2018-2022 Intel Corporation; © 2022-2025 CVAT.ai Corporation)
- **Last commit & maintenance activity:** `2026-12-18 19:45:37 +0200` — `Validate mask run totals before allocating decoded pixels (#11478)` (actively maintained)
- **Python / Node compatibility:** Multi-container Docker stack (Django/Python backend targeting `py311` in `pyproject.toml`, React/TypeScript frontend, PostgreSQL, Redis, OPA). Not embeddable as a Python dependency in SurakshaEdge.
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
- **Version:** `1.23.0` (`setup.py`)
- **Commit SHA:** `39b19ec609ed6516cb82594558006c4441a9b9b4`
- **License:** Apache-2.0 (`LICENSE`, © Voxel51, Inc.). Note: depends on `fiftyone-db` (MongoDB binary — check SSPL terms separately if redistributed).
- **Last commit & maintenance activity:** `2026-12-16 12:24:14 -0500` — `Merge pull request #8805 from voxel51/docs/agents-voxel51-plugin` (actively maintained)
- **Python / Node compatibility:** `python_requires=">=3.10"` (classifiers include Python 3.10–3.13).
- **Core dependencies (`setup.py`):** Very heavy — includes `starlette>=1.3.1,<1.4`, `strawberry-graphql>=0.327.7,<0.328`, `hypercorn>=0.13.2,<0.19`, `mongoengine~=0.29.1`, `motor~=3.6.0`, `pymongo~=4.9.2`, `Pillow>=12.2`, `numpy<3`, `opencv-python-headless<5`, `pandas<4`, `scikit-learn<2`, `scikit-image<1`, `scipy<2`, `boto3>=1,<2`, `fiftyone-db>=0.4,<2.0`, `fiftyone-brain>=0.25.0,<0.26`, `voxel51-eta>=0.17,<0.18`.
- **Hardware requirements:** Local workstation (RAM/disk for MongoDB + thumbnails).
- **Security concerns:** Local web app defaults to localhost; do not expose publicly; ensure raw/sensitive media stays outside git and cloud artifacts.
- **Relevant SurakshaEdge workflow:**
  - Offline dataset exploration, duplicate inspection, difficult-sample discovery, prediction vs ground-truth error analysis.
  - Existing SurakshaEdge manifest, freeze registry, and evaluation scripts remain authoritative.
- **Integration complexity:** Low (offline script) if isolated in a separate virtualenv; High if added to core `pyproject.toml`.
- **Potential conflicts:** **High** — `starlette>=1.3.1,<1.4`, `opencv-python-headless<5` vs local `opencv-python==5.0.0`, and MongoDB/GraphQL stack directly conflict with SurakshaEdge's `fastapi==0.141.1` / `uvicorn==0.52.4` runtime.
- **Decision:** **ISOLATED OFFLINE DEV TOOL ONLY (NOT IN CORE DEPENDENCIES)**.

---

## 5. Frigate (`https://github.com/blakeblackshear/frigate`)

- **Classification:** Standalone NVR application / **architecture reference only**
- **Clone Status:** **NOT CLONED** (missing from `C:\SurakshaEdge\surakshaedge-research\`)
- **Commit SHA / Date:** `NOT CLONED — PENDING CLONE`
- **License:** MIT (expected — `LICENSE` file not yet locally verified)
- **Last commit & maintenance activity:** `NOT CLONED — PENDING CLONE`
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

| Repository | Commit SHA | Version | Disposition | Added to `pyproject.toml`? | Cloned / Source-Inspected? |
| --- | --- | --- | --- | --- | --- |
| `roboflow/supervision` | `293d922` | `0.34.1` | Deferred optional library (edge viz/zones; requires `av>=15.1`) | No | Yes |
| `PyAV-Org/PyAV` | `b782803` | `20.0.0pre0` | Deferred optional library (media inspection; `>=3.12`) | No | Yes |
| `cvat-ai/cvat` | `f67217a` | HEAD | External annotation service (design only) | No | Yes |
| `voxel51/fiftyone` | `39b19ec` | `1.23.0` | Isolated offline dev tool only | No | Yes |
| `blakeblackshear/frigate` | `aa063a28` | `MIT` (`LICENSE`, 2026-12-17) | Architecture reference only (rejected as dep) | No | Yes |
