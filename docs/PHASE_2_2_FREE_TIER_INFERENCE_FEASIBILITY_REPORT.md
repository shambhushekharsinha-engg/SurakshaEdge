# SurakshaEdge Phase 2.2 — Free-Tier Inference Hosting Feasibility & Benchmark Plan

> **Decision:** `PARTIAL PASS`
> **Baseline:** `main` @ `06a9d1085639e4e2da6addbb2482e503fef04694` (`06a9d10`, ahead of `origin/main` by 56 commits)
> **Date Checked:** `2026-12-20`
> **Scope:** Research, repository audit, and feasibility planning only. Zero deployments, zero account links, zero payment details, zero credits consumed.

---

## 1. Git Starting & Final State
- **Repository:** `C:\SurakshaEdge\surakshaedge`
- **Branch:** `main` (local only, not pushed to `origin`)
- **Starting SHA:** `06a9d10`
- **Final SHA:** recorded in the commit containing this report
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, `results/ur_fall_*.json`, and all model weights).

---

## 2. Repository Workload Audit (Measured Facts vs Estimates)
- **Entry point:** `api.main:app` (FastAPI + Uvicorn ASGI, WebSockets `/ws/alerts`, `/stream/status`).
- **Model Artifacts (Measured):**
  - `models/yolov8n-pose.pt`: `6,832,633 bytes` (~6.5 MB)
  - `models/audio_cnn.onnx`: `113,075 bytes` (~110 KB)
  - Experimental pilot ONNX files (`audio_cnn_mivia_real.onnx`, `audio_cnn_retrained_pilot.onnx`) are excluded from cloud deployment via `.modalignore`.
- **Known Runtime Limitations (Preserved):**
  - Live webcam path is **video-only** (`audio_available: false`).
  - `SinglePersonFallDetector` (`edge/fall_detector.py`) is **not** wired into the live webcam loop.
  - Missing model weights fail closed as `MODEL_UNAVAILABLE`.
  - CPU-only inference is the current cloud default (`MODAL_GPU=none`); no GPU requirement is enforced by code.
  - Root `requirements.txt` excludes `ultralytics`/`torch`/`opencv` (cloud API-only); `deployment/modal/requirements.txt` includes `opencv-python-headless` and `ultralytics`.
- **Measured vs Unknown Resource Requirements:**
  - Startup RAM, YOLOv8-Pose load RAM, peak inference RAM, sustained CPU FPS, and end-to-end WebSocket round-trip latency on target cloud hardware are **UNKNOWN** (require physical benchmarking in Phase 2.3).
  - Note: `api/main.py` contains telemetry placeholders (lines 185–186) that should not be mistaken for measured hardware benchmarks.

---

## 3. Provider-by-Provider Findings & Official Sources (Checked `2026-12-20`)

### A. Oracle Cloud Always Free (Ampere A1)
- **Free resource type:** Always Free compute allocation (ARM64 Ampere A1, up to 4 OCPUs / 24 GB RAM across tenancy).
- **Zero-spend protection:** **ZERO-SPEND NOT GUARANTEED** — requires payment card verification at signup; upgrading to Pay-As-You-Go introduces overage risk; idle A1 instances are subject to reclamation after 7 days; free capacity is often unavailable in popular regions.
- **Official sources:** Oracle Cloud Free Tier documentation & pricing pages (`https://www.oracle.com/cloud/free/`, `https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm`).

### B. Modal (Starter Plan)
- **Free resource type:** Included monthly compute credits ($30/month advertised on Starter plan).
- **Zero-spend protection:** **ZERO-SPEND NOT GUARANTEED** — payment method / billing path applies past the monthly credit allowance unless a hard stop is verified; scale-to-zero (`min_containers=0`) prevents *idle* charges but does not prevent charges while containers run.
- **Strengths:** Existing `deployment/modal/` foundation already validated offline (`py_compile` exit `0`), native FastAPI ASGI + WebSocket support.
- **Official sources:** Modal Pricing & Docs (`https://modal.com/pricing`, `https://modal.com/docs`).

### C. Hugging Face Spaces (CPU Basic) — Corrected in Phase 2.2B
- **Free resource type:** CPU Basic hardware (2 vCPU, 16 GB RAM, 50 GB ephemeral disk) is listed as `$0/hr`, **but** hardware price must be distinguished from account eligibility.
- **Eligibility & Zero-spend protection:** **ZERO-SPEND NOT GUARANTEED** — Creating/running personal **Gradio** or **Docker** Spaces requires a **PRO** subscription (paid) under current Hugging Face policy; **Static** Spaces cannot execute a custom FastAPI inference backend. Note: exact live policy verification against `https://huggingface.co/pricing` and `https://huggingface.co/docs/hub/billing` is blocked in this offline sandbox (`UNKNOWN` whether any legacy/exempt personal free path remains).
- **Caveats:** Sleeps after 48h of inactivity; WebSocket stability and continuous webcam inference ToS compatibility are unverified.
- **Official sources:** `https://huggingface.co/docs/hub/spaces-overview`, `https://huggingface.co/docs/hub/spaces-gpus`, `https://huggingface.co/pricing`, `https://huggingface.co/docs/hub/billing`.

### D. Google Cloud Always Free (`e2-micro`)
- **Free resource type:** Always Free VM (shared vCPU, 1 GB RAM, 1 GB/month egress).
- **Compatibility:** **INCOMPATIBLE** — 1 GB RAM is insufficient for Python + PyTorch + Ultralytics YOLOv8-Pose + OpenCV; billing account required.
- **Official sources:** Google Cloud Free Tier (`https://cloud.google.com/free`).

---

## 4. Provider Comparison Table

| Provider | Free resource type | CPU/RAM | GPU | WebSocket | Cold start | Free-tier duration | Hard zero-spend protection | Compatibility | Overall result |
|---|---|---|---|---|---|---|---|---|---|
| **Oracle Cloud Always Free (A1)** | Always Free VM | Up to 4 OCPU / 24 GB (ARM64) | None | Yes | None (while running) | Ongoing (idle reclamation after 7 days) | No (card verification / PAYG risk) | ARM64 wheels need test | `ZERO-SPEND NOT GUARANTEED` |
| **Modal Starter** | Monthly credit ($30/mo) | Configurable CPU | Optional paid GPU | Yes | Yes (scale-to-zero) | Ongoing credit policy | No (unverified hard cap) | Existing foundation ready | `ZERO-SPEND NOT GUARANTEED` |
| **Hugging Face Spaces (CPU Basic)** | Free hardware price, **PRO** required for personal Gradio/Docker | 2 vCPU / 16 GB RAM | None on free tier | Needs live test | Sleeps after 48h idle | Subject to plan eligibility | No (PRO required for personal Docker/Gradio; Static cannot run FastAPI) | Static incompatible; Docker gated by PRO | `ZERO-SPEND NOT GUARANTEED` |
| **Google Cloud Free (`e2-micro`)** | Always Free VM | Shared vCPU / 1 GB RAM | None | Yes | None | Ongoing | No (billing account required) | Insufficient RAM | `INCOMPATIBLE` |

---

## 5. Recommended Architecture

**Recommendation: Option C — Keep local inference for now and use cloud hosting only for dashboard/API services.**

- Preserve **Vercel** as the planned frontend, **Supabase** as the planned database/auth/storage layer, **Render** as a fallback during migration, and **Modal** (`deployment/modal/`) as an optional deployment adapter.
- **Defer cloud inference pilot:** After the Phase 2.2B Hugging Face eligibility correction, **no evaluated provider currently qualifies as demonstrably zero-spend safe** for a personal account running a custom FastAPI + YOLOv8-Pose inference backend. Do not weaken the zero-budget requirement.

---

## 6. Future Benchmark Protocol (Phase 2.3)
Record actual measured values (never estimates) for:
1. Cold-start time & model-load time (`yolov8n-pose.pt` + `audio_cnn.onnx`)
2. Peak RAM and CPU utilization
3. Per-frame preprocessing time and model inference latency (`p50`/`p95`)
4. WebSocket round-trip latency and sustained FPS (1 active camera session)
5. Disconnect/reconnect behavior and error rate

---

## 7. Risks, Unknowns & Phase Decision
- **Unresolved unknowns:** Exact deep-link verification of every provider's current ToS/rate limits, real RAM/CPU/FPS numbers on Hugging Face Spaces CPU Basic, and whether Modal Starter offers an enforceable hard stop at `$0` overage.
- **Final Phase Decision:** **`PARTIAL PASS`** — research and comparison are grounded in repository facts and documented zero-spend criteria; physical testing and live billing-cap verification remain pending outside this offline sandbox.
