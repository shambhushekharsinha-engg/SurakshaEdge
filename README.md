<div align="center">

# 🛡️ SurakshaEdge
### Edge AI prototype for detecting physical assault and vocal distress in CCTV footage
**SEVA FIRST Rashtriya Youth Innovation Challenge 2026**  
**Category Track II:** Diploma & Higher Education · **Theme 2:** Local Community Level Innovations (`REG-008` Women & Child Safety)  
**Proposal ID:** `REG-008-OP-024` · **Team:** SingleThread  
**Institution:** Greater Noida Institute of Technology (GNIOT), Knowledge Park II, Greater Noida, UP

[![CI](https://github.com/shambhushekharsinha-engg/SurakshaEdge/actions/workflows/ci.yml/badge.svg)](https://github.com/shambhushekharsinha-engg/SurakshaEdge/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Live Demo](https://img.shields.io/badge/Live%20Demo%20(Simulated)-surakshaedge.onrender.com-00C7B7?style=for-the-badge&logo=render&logoColor=white)](https://surakshaedge.onrender.com)
[![License](https://img.shields.io/badge/license-AGPL--3.0-orange?style=for-the-badge)](LICENSE)

<br/>

<a href="https://surakshaedge.onrender.com">
  <img src="docs/images/project_thumbnail.png" alt="SurakshaEdge Project Banner" width="850px" style="border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.4);" />
</a>

<p align="center">
  <b>🌐 Hosted Simulation Dashboard:</b> <a href="https://surakshaedge.onrender.com">https://surakshaedge.onrender.com</a><br/>
  <i>(Simulated event demonstration with Mapbox/Esri campus GIS, WebSocket dispatch, and score gauges — no live camera connected)</i>
</p>

</div>

---

## Project status (read this first)

This is a **software prototype**. It is honest about what exists today and what is still in progress:

| Area | Status |
|---|---|
| Pose-based kinematic distress score (`YOLOv8-Pose` + `contact_flag`) | **Implemented.** Unit tested on synthetic skeletons (`edge/kinematics.py`, `edge/contact_flag.py`) |
| Audio distress branch (`MFCC` 40×98 + ONNX CNN / energy fallback) | **Implemented.** Ships a prototype `models/audio_cnn.onnx` trained on synthetic data; falls back cleanly to `energy_fallback` (loudness) if absent. `/health` and the dashboard expose the active mode |
| 1.5 s temporal fusion gate (`ADVISORY` & `ALERT` tiers) | **Implemented & unit tested** (truth table cases A–I in `tests/unit/test_fusion.py`) |
| Privacy layer (5 s RAM ring buffer, `AES-256-GCM`, retention purge, audit log) | **Implemented & tested** (`tests/privacy/test_privacy_system.py`) |
| FastAPI REST API, WebSocket alerts, SQLite event store | **Implemented & tested** (`tests/unit/test_api_endpoints.py`) |
| Operator dashboard (Leaflet GIS map, alert feed, score detail, inspector) | **Implemented** (`dashboard/index.html`) |
| Automated CI test suite | **Passing** on Python 3.11 & 3.12 (`ruff`, `bandit`, `pytest`) — see GitHub Actions badge |
| Evaluation on consented real recorded clips (recall, false-alarm rate) | **Not yet reported.** In progress (`eval/run_eval.py`) |
| Real-data MFCC-CNN accuracy benchmark | **Not yet reported** (synthetic training only so far) |
| NVIDIA GPU / TensorRT benchmarks | **Design estimate only (`35.2 ms` budget); not yet measured on GPU hardware** |
| Physical hardware box / enclosure / campus pilot | **Not built.** SurakshaEdge is a **₹0 software-only retrofit**; any enclosure graphic is an illustrative concept only |
| Integration with emergency services (`112`) | **Not built.** Planned |

### About the hosted demo
The dashboard at **https://surakshaedge.onrender.com** is a **demonstration using simulated events** (`SURAKSHA_DEMO_MODE=1`). No live CCTV camera or microphone is connected. Visual elements such as the skeleton canvas and optional hardware concept render are **illustrative**, not output of live camera inference. Use **Run Live Demo (<3s)** or **Simulate ALERT [DEMO]** to trigger a simulated scenario.

### About the pitch video
The narration in the pitch video ([https://youtu.be/RvBzNZJznlI](https://youtu.be/RvBzNZJznlI)) is AI-generated text-to-speech, and the dashboard sequences shown in it are simulated. It is not a recording of live camera detection.

---

## 📸 System Interface & Walkthrough Visuals

<div align="center">

| 🗺️ **Leaflet GIS Campus Cockpit (Simulated Demo)** | 👁️ **CCTV & Skeleton Inspector (Illustrative Visual)** |
|:---:|:---:|
| <img src="docs/images/dashboard_map.png" width="420px" alt="Live GIS Map" /> | <img src="docs/images/cctv_alert_skeleton.png" width="420px" alt="CCTV Skeleton Tracking" /> |
| *Campus GIS with gate camera markers, score gauges, and `SIMULATED` incident cards.* | *Illustrative COCO-17 skeleton & kinematics breakdown (`V_w`, `A_j`, `Q_p`, `K_t`).* |

| 📐 **Optional Enclosure Concept Render (Not Built)** | ⚡ **Interactive OpenAPI / Swagger Docs** |
|:---:|:---:|
| <img src="docs/images/cad_enclosure.png" width="420px" alt="Concept Enclosure Render" /> | <img src="docs/images/swagger_api_docs.png" width="420px" alt="Swagger API Docs" /> |
| *Illustrative concept only — core product is a ₹0 software retrofit on existing servers.* | *FastAPI Swagger UI at `/docs` with `/health`, `/events`, `/cameras`, and `/simulate`.* |

</div>

---

## The problem

Safety tools such as SOS apps (`112 India`, `Himmat Plus`) and panic buttons require a conscious victim action. Public CCTV mostly records for post-incident investigation and is rarely watched live. Sending continuous video streams to the cloud adds delay, bandwidth cost (~4 Mbps per 1080p stream), and DPDP privacy risk, while single-signal alarms cause high false positives.

Context from published sources:
- **NCRB *Crime in India 2023*** recorded **4,48,211 crimes against women** and **1,77,335 crimes against children** (police-recorded cases).
- On **4 August 2026**, a teenage girl was assaulted on a moving bus during a 47 km ride from Pari Chowk, Greater Noida, to Delhi. News reports note the bus passed CCTV-covered locations and police posts without triggering intervention; footage was used only afterwards to trace it (*The Week*, *The Wire*, *Newslaundry*).

SurakshaEdge explores whether existing IP cameras can raise an alert autonomously, locally, without a button press. It does not claim to have prevented any crime.

---

## How it works

```text
Video (RTSP, file, webcam) --> YOLOv8-Pose + tracking --> kinematic score K_t --> \
                                                                                    1.5 s temporal gate --> AES-256-GCM event --> FastAPI / WebSocket --> dashboard
Audio (mic or WAV) ---------> MFCC (40 x 98) -> CNN / fallback --> audio score S_t -> /
```

1. **Vision (`edge/kinematics.py`, `edge/contact_flag.py`):** For each tracked person (COCO-17 keypoints):
   - `V_w`: normalized wrist speed relative to torso length `min(1, v_wrist / (3 · L_torso))`, modulated by trajectory spectral entropy.
   - `A_j`: elbow limb angular velocity `min(1, ω_limb / 12 rad/s)`.
   - `Q_p`: close-contact flag = `1.0` **only** when two bounding boxes overlap (`IoU >= 0.15`) **and** their centroids are closing faster than `0.5 · L_torso/s` (suppresses stationary crowds/friends).
   - `K_t = 0.40 · V_w + 0.30 · A_j + 0.30 · Q_p`. Vision flag asserts when smoothed `K_t >= 0.62` for `>= 0.4 s`.
2. **Audio (`edge/audio.py`):** 16 kHz mono audio, 1 s window, 0.25 s hop, 40 MFCC coefficients (`1 × 40 × 98` tensor). Outputs distress score `S_t` (`>= 0.70` flag). If no trained ONNX model is loaded, it uses an `energy_fallback` mode (**loudness heuristic, not scream classification**), clearly labelled in `/health` and the UI.
3. **Temporal Gate (`edge/fusion.py`):** An `ALERT` requires both flags within `1.5 s`. Isolated single-signal spikes route to `ADVISORY` for operator inspection. A `10 s` cooldown prevents repeat alert storms.
4. **Privacy (`edge/privacy.py`):** Video frames stay in a 5-second volatile RAM ring buffer (`150 frames`). Nothing is written to disk in normal operation. On an `ALERT`, a short clip packet is encrypted in memory with `AES-256-GCM`.

*Weights and thresholds are initial engineering values and have not yet been tuned on a held-out set of real clips.*

---

## Performance numbers (measured vs. design target)

Measured using `python scripts/measure_pose_latency.py --source data/clips/synthetic_short.mp4 --frames 60 --warmup 10` on **Windows-11 (`10.0.26200-SP0`), Intel64 Family 6 Model 154 (12 CPUs), GPU: none, 2026-12-09** ([results/latency_cpu_measured.json](results/latency_cpu_measured.json)):

| Stage | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Source / Status |
|---|---|---|---|---|---|
| `YOLOv8n-Pose` inference (`imgsz=640`, CPU) | **70.6** | **105.4** | **129.8** | **75.7** | **Measured on CPU** (`2026-12-09`) |
| Total per-frame pose + copy loop (CPU) | **73.2** | **108.1** | **132.8** | **78.5** | **Measured on CPU (`13.7 FPS`)** |
| Full pipeline budget (GPU / TensorRT FP16) | `35.2` *(budget)* | — | — | — | **Design target only (not measured on GPU)** |
| End-to-end trigger to dashboard | `< 450 ms` *(ceiling)* | — | — | — | **Design ceiling (detection needs ≥0.4 s + 1 s window)** |

To reproduce on your own machine:
```bash
python scripts/measure_pose_latency.py --source data/clips/synthetic_short.mp4 --frames 300
python scripts/privacy_probe.py --seconds 600 --process-filter python
```

## Evaluation

| Class | Clips | Result |
|---|---|---|
| Staged positives (consented adults) | pending | pending (real-clip runs via `eval/run_eval.py`) |
| Hard negatives (sports, dance, hugging, crowds) | pending | pending |

---

## Cost model (software-only retrofit)

| Cost Head | SurakshaEdge (Software Retrofit) | Traditional Smart Pole / Kiosk |
|---|---|---|
| Hardware capex | **₹ 0** (reuses existing IP cameras & servers) | ≈ ₹ 1.5–2.5 lakh per point |
| Software licences | **₹ 0** (open-source; YOLOv8 AGPL-3.0 commercial rollout needs enterprise licence) | Vendor licence + AMC |
| Continuous cloud upload | **₹ 0** (0 kbps steady-state RAM processing) | Continuous SIM/fibre + cloud storage |
| Optional pilot GPU node | ≈ ₹ 40,000 one-time *(only if no campus GPU exists)* | N/A |

---

## Quick start

Requires **Python 3.11+**.

```bash
git clone https://github.com/shambhushekharsinha-engg/SurakshaEdge.git
cd SurakshaEdge
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell; source .venv/bin/activate on Linux/macOS
pip install -r requirements.txt
```

Download pose weights (requires internet, saved under `models/`):
```bash
python -c "from ultralytics import YOLO; YOLO('yolov8n-pose.pt')"
```

Set secrets (see `.env.example`), run the test suite, and start the dashboard:
```powershell
$env:SURAKSHA_KEY = python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"
$env:SURAKSHA_API_TOKEN = "choose-a-long-random-string"
$env:SURAKSHA_DEMO_MODE = "1"
pytest -q
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000` and click **Run Live Demo (<3s)** or **Simulate ALERT [DEMO]**.

---

## Privacy and responsible use

- **DPDP Act 2023 Alignment:** Follows data-minimisation, purpose-limitation, storage-limitation, and security-safeguard principles. *This is a design intention, not a legal compliance certification; real campus deployments require legal review, consent, and notice signage.*
- **No Biometric Tracking:** No facial recognition or identity re-ID.
- **Human-in-the-Loop:** Alerts notify a human operator for verification; the system never accuses individuals or dispatches autonomously without oversight.
- **Data Consent:** Recordings used in training/evaluation must come from consenting adults with written permission.

---

## Roadmap

1. Run `eval/run_eval.py` on consented real clips and publish recall & false-alarm rates with 95% Wilson intervals.
2. Train and benchmark `audio_cnn.onnx` on consented real scream datasets vs. baseline.
3. Measure GPU TensorRT FP16/INT8 latency on named edge hardware.
4. Add dashboard clip face-blur, multi-camera failover verification, and SMS/112 control-room integration.
5. Execute permissioned GNIOT campus RTSP pilot (`Day 63–75`).

---

## Team

| Member | Role & Verified Contributions |
|---|---|
| **Shambhu Shekhar Sinha** *(Team Leader)* | Lead Developer & AI Architect — designed and built the core software pipeline, kinematics, audio module, fusion gate, privacy ring buffer, FastAPI backend, dashboard, CI, and documentation |
| **Vaibhav Kumar Tiwari** *(Team Member)* | QA, Benchmarking & Bug Remediation — automated test execution, edge latency profiling, dataset validation, scenario injection, and bug tracking. Completed work is logged in [CONTRIBUTIONS.md](CONTRIBUTIONS.md) |

## Licence & Sources

- **Licence:** GNU Affero General Public License v3.0 ([LICENSE](LICENSE)). Ultralytics YOLOv8 is AGPL-3.0; commercial proprietary rollouts require an Ultralytics enterprise licence.
- **Sources:** NCRB *Crime in India 2023*; *The Week* (31 Aug 2026), *The Wire* (6 Sep 2026), *Newslaundry* (10 Sep 2026); Jocher et al., *Ultralytics YOLOv8* (2023); Lin et al., *COCO* (ECCV 2014); Piczak (IEEE MLSP 2015).

---

## Phase 0.12 Mission Control & Dataset Governance

- **Mission Control API (`api/mission_control.py`)**:
  - `GET /api/mission-control/readiness`: Separate `software_health`, `model_availability`, `dataset_readiness`, and `real_world_validation` (`BLOCKED_NO_APPROVED_MEDIA` until >= 75 approved clips).
  - `GET /api/mission-control/incidents` & `POST /api/mission-control/incidents`: SQLite-persisted explainable multimodal incidents.
  - `POST /api/mission-control/incidents/{incident_id}/transition`: Server-side validated operator lifecycle (`NEW` -> `ACKNOWLEDGED` -> `INVESTIGATING` -> `RESOLVED`, `ESCALATED`, `FALSE_ALARM`) with append-only `activity_history`.
  - `POST /api/mission-control/demo/{scenario_id}`: 4 isolated `SIMULATED DEMONSTRATION` scenarios (`possible_fall_collapse`, `loud_cheering_no_distress`, `missing_audio_modality`, `uncertain_conflicting_evidence`).
- **Documentation**: [PHASE012_ARCHITECTURE.md](docs/PHASE012_ARCHITECTURE.md), [PHASE012_OPERATOR_GUIDE.md](docs/PHASE012_OPERATOR_GUIDE.md), [PHASE012_DEMO_SCRIPT.md](docs/PHASE012_DEMO_SCRIPT.md), [PHASE012_FINAL_ACCEPTANCE.md](docs/PHASE012_FINAL_ACCEPTANCE.md).

