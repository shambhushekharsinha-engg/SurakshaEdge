# SurakshaEdge — Screen 2 Submission Dossier (Updated & Aligned)
**SEVA FIRST Rashtriya Youth Innovation Challenge 2026**  
**Track:** Category Track II: Diploma and Higher Education  
**Theme:** Theme 2: Local Community Level Innovations — REG-008 Women and Child Safety and Development  
**Proposal ID:** REG-008-OP-024  
**Team Name:** SingleThread (SurakshaEdge)  
**Institution:** Greater Noida Institute of Technology (GNIOT), Knowledge Park II, Greater Noida, UP  

---

## Submission Summary

| Deliverable | Portal Value / Link | Status |
|---|---|---|
| **Pitch Deck PDF** | `SurakshaEdge_SEVA_FIRST_Deck_v2_corrected.pdf` | Uploaded on Screen 1 |
| **5-Minute Video Pitch URL** | `https://youtu.be/RvBzNZJznlI` *(with simulation/TTS disclosure in description)* | Submitted |
| **Prototype Status** | `Working Software / App MVP` *(TRL 3 advancing to TRL 6)* | Aligned |
| **Live Simulation Dashboard** | `https://surakshaedge.onrender.com` *(Simulation Mode active)* | Live |
| **GitHub Repository & CI** | `https://github.com/shambhushekharsinha-engg/SurakshaEdge` | Green CI |

---

## 1. Explanation of Proposed Solution (Point 1)
SurakshaEdge is a software-only edge AI layer that retrofits existing IP/CCTV cameras and campus servers to autonomously detect physical assault and vocal distress without requiring the victim to reach for a phone or press an SOS trigger.

1. **Vision Branch (`YOLOv8n-Pose`, COCO-17 Keypoints, `640×640`):**
   - `K_t = 0.40·V_w + 0.30·A_j + 0.30·Q_p`
   - `V_w = min(1, v_wrist / (3·L_torso))` (normalized wrist speed, entropy-modulated)
   - `A_j = min(1, ω_limb / 12 rad/s)` (elbow angular velocity)
   - `Q_p = 1.0` **only** when `IoU >= 0.15` **AND** centroids close faster than `0.5·L_torso/s` (suppresses stationary crowds/friends)
   - Vision flag asserts when smoothed `K_t >= 0.62` sustained for `>= 0.4 s`.
2. **Acoustic Branch (`16 kHz`, `1 s` window, `0.25 s` hop, `40 MFCCs` -> `1×40×98`):**
   - Compact CNN outputs vocal distress probability `S_t in [0, 1]` (`S_flag` at `S_t >= 0.70`).
   - Falls back transparently to a labelled `energy_fallback` mode (loudness heuristic) when no verified scream CNN model is loaded; exposed via `/health` and UI badges.
3. **1.5-Second Temporal Coincidence Gate:**
   - `ALERT` fires only when `K_flag` and `S_flag` coincide within `1.5 s` (`10 s` cooldown).
   - Isolated single-signal events emit `ADVISORY` for human review.
4. **Privacy-First Edge Design:**
   - 5-second volatile RAM ring buffer (`150 frames @ 30 FPS`), zero continuous disk writes or cloud video uploads.
   - Emergency packets encrypted in memory using `AES-256-GCM` over FastAPI WebSocket.
   - Designed around India's DPDP Act 2023 data-minimisation principles (formal legal compliance, consent, and notice apply before any campus rollout).

---

## 2. Software Prototype Highlights (Point 2)
- **Status:** Working Software / App MVP (Entry TRL 3 → Target TRL 6).
- **Live Simulation Demo:** `https://surakshaedge.onrender.com` (labelled `SIMULATION MODE` — no live camera attached).
- **Automated Test Suite:** Full `pytest` unit, integration, API, and RAM privacy tests passing on GitHub Actions CI (`ruff` + `bandit` + Python 3.11/3.12).
- **Open Work:** Evaluation on consented real assault and hard-negative clips (`eval/run_eval.py`) and GPU TensorRT benchmarks in progress.

---

## 3. Drawings & Conceptual Architecture (Point 3)
SurakshaEdge is a **100% software retrofit** requiring no custom PCB, sensor fabrication, or physical enclosure build:
```text
[Existing IP/CCTV RTSP + 16 kHz Audio]
  -> [Decode 640x640 + 40-band MFCC (98x40)]
  -> [YOLOv8-Pose K_t | MFCC-CNN/Fallback S_t]
  -> [1.5s Temporal Gate]
  -> [Volatile RAM AES-256-GCM Packet -> FastAPI WebSocket -> Leaflet Dashboard & Local Relay]
```
Any 3D enclosure view shown in the UI/video is an illustrative concept render only.

---

## 4. Calculations & Measured CPU Latency (Point 4)
### Measured CPU Pose Latency (`2026-12-09`, `results/latency_cpu_measured.json`)
Machine: `Windows-11-10.0.26200-SP0 | Intel64 Family 6 Model 154 (12 CPUs) | GPU: none` (`60` frames after `10` warm-up, `imgsz=640`, `data/clips/synthetic_short.mp4`):
- **Model forward-pass inference:** `70.6 ms` p50 | `105.4 ms` p95 | `129.8 ms` p99 (`75.7 ms` mean)
- **Total per-frame loop:** `73.2 ms` p50 | `108.1 ms` p95 | `132.8 ms` p99 (`78.5 ms` mean → **`13.7 FPS`** CPU throughput)

### Design-Time Calculations (Target GPU / TensorRT Budget — To Be Measured in Phase 5)
- **MFCC Tensor:** `floor((16000 - 400) / 160) + 1 = 98` frames × `40` mel filters (`98 × 40`) every `0.25 s`.
- **Target GPU Per-Frame Budget:** `35.2 ms` (`≈ 28 FPS` — RTSP `4.2` + Preproc `2.1` + YOLOv8 TensorRT `14.2` + Kinematics `3.6` + Gate `1.6` + AES-GCM `2.9` + Dispatch `6.6`); trigger-to-dashboard ceiling `< 450 ms`.
- **Joint False-Alarm Estimate:** Under independence (`p_v = 0.20`, `p_a = 0.15`), `p_joint ≈ 0.03 (3%) < 5%` target (pending real-clip validation).
- **Cloud Bandwidth Savings:** `0 kbps` continuous upload vs. `~4 Mbps` per 1080p stream (`~400 Mbps` for 100 cameras).

---

## 5. Cost Breakdown (Point 5)
- **Hardware Capex (Existing Cameras & Server):** **₹ 0** (software retrofit on installed infrastructure)
- **Software & Open-Source Stack:** **₹ 0** (YOLOv8 is AGPL-3.0; commercial deployment needs enterprise licence or AGPL release)
- **Continuous Cloud Upload / Civil Work:** **₹ 0**
- **Optional Pilot Edge GPU Node** *(only if no campus GPU exists)*: **≈ ₹ 40,000 one-time** (indicative)

---

## 6. Team Roles, 75-Day Plan, Gaps & Risks (Points 6–9)
- **Shambhu Shekhar Sinha** (Lead Developer & AI Architect): 100% core software, pipeline, backend, UI, CI/CD, and documentation.
- **Vaibhav Kumar Tiwari** (Team Member · QA, Benchmarking & Bug Remediation): test execution, latency profiling, dataset validation, scenario injection, bug tracking (logged in `CONTRIBUTIONS.md`).
- **TRL:** Entry `TRL 3` → Target `TRL 6` (Day 75 campus pilot).
- **Key Gaps & Mitigations:** Real-clip eval pending (`eval/run_eval.py`); `energy_fallback` limitation vs. consented `audio_cnn.onnx`; `Q_p` AND-gating for dense crowds; DPDP privacy-by-design (`5 s` RAM buffer, no biometrics, consent & legal review before rollout).
