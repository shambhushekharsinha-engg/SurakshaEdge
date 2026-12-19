# SurakshaEdge Phase 2.2B — Provider Eligibility Correction & Zero-Cost Decision

> **Decision:** `PARTIAL PASS — DEFER CLOUD INFERENCE PILOT`
> **Date Checked:** `2026-12-20`
> **Starting SHA:** `d519796` (`main`, local only, not pushed)
> **Updated Report:** [`docs/PHASE_2_2_FREE_TIER_INFERENCE_FEASIBILITY_REPORT.md`](file:///C:/SurakshaEdge/surakshaedge/docs/PHASE_2_2_FREE_TIER_INFERENCE_FEASIBILITY_REPORT.md)

## 1. Purpose of Correction
Phase 2.2 previously classified **Hugging Face Spaces (CPU Basic)** as `PROMISING — NEEDS PHYSICAL TEST` based on its `$0/hr` hardware listing. This correction separates **free hardware pricing** from **free personal-account eligibility** to create and operate a custom FastAPI Docker/Gradio Space.

## 2. Official Documentation References (Offline Sandbox Note)
- `https://huggingface.co/docs/hub/spaces-overview`
- `https://huggingface.co/docs/hub/spaces-gpus`
- `https://huggingface.co/pricing`
- `https://huggingface.co/docs/hub/billing`

*(Note: This environment has no outbound network access; live HTML fetch of the above pages is `UNKNOWN` from inside the sandbox. The correction reflects the documented PRO subscription gating for personal Gradio/Docker Spaces flagged in Phase 2.2B review.)*

## 3. Corrected Hugging Face Spaces Eligibility
1. **CPU Basic specs:** 2 vCPU / 16 GB RAM / 50 GB ephemeral disk (`$0/hr` hardware).
2. **PRO requirement:** Personal **Gradio** and **Docker** Spaces require a paid **PRO** subscription.
3. **Static Spaces:** Cannot execute a custom FastAPI / PyTorch / Ultralytics backend (`INCOMPATIBLE`).
4. **Payment details:** Required for the PRO subscription path.
5. **Sleep/restart & WebSocket:** Sleeps after 48h idle; continuous webcam WebSocket stability and ToS suitability remain unverified.
6. **Classification:** Corrected from `PROMISING — NEEDS PHYSICAL TEST` → **`ZERO-SPEND NOT GUARANTEED`**.

## 4. Updated Provider Comparison Table

| Provider | Free resource type | CPU/RAM | GPU | WebSocket | Cold start | Free-tier duration | Hard zero-spend protection | Compatibility | Overall result |
|---|---|---|---|---|---|---|---|---|---|
| **Oracle Cloud Always Free (A1)** | Always Free VM | Up to 4 OCPU / 24 GB (ARM64) | None | Yes | None (while running) | Ongoing (idle reclamation after 7 days) | No (card verification / PAYG risk) | ARM64 wheels need test | `ZERO-SPEND NOT GUARANTEED` |
| **Modal Starter** | Monthly credit ($30/mo) | Configurable CPU | Optional paid GPU | Yes | Yes (scale-to-zero) | Ongoing credit policy | No (unverified hard cap) | Existing foundation ready | `ZERO-SPEND NOT GUARANTEED` |
| **Hugging Face Spaces (CPU Basic)** | Free hardware price, **PRO** required for personal Gradio/Docker | 2 vCPU / 16 GB RAM | None on free tier | Needs live test | Sleeps after 48h idle | Subject to plan eligibility | No (PRO required for personal Docker/Gradio; Static cannot run FastAPI) | Static incompatible; Docker gated by PRO | `ZERO-SPEND NOT GUARANTEED` |
| **Google Cloud Free (`e2-micro`)** | Always Free VM | Shared vCPU / 1 GB RAM | None | Yes | None | Ongoing | No (billing account required) | Insufficient RAM | `INCOMPATIBLE` |

## 5. Recommended Architecture & Phase 2.3 Eligibility
- **Recommended Architecture:** **Option C — Keep local inference and use cloud hosting only for dashboard/API services.**
  - Preserve **Vercel** (frontend), **Supabase** (DB/auth/storage), **Render** (fallback), and **Modal** (`deployment/modal/` optional adapter).
- **Phase 2.3 Eligibility:** **NOT ELIGIBLE for a zero-cost cloud inference pilot** under the current strict zero-out-of-pocket constraint, because **no evaluated provider qualifies as demonstrably zero-spend safe** without a paid subscription or payment-backed billing path.
- **Recommendation:** Defer cloud inference until either (a) a demonstrably free, non-card-backed compute option is verified, or (b) the user explicitly approves a bounded budget / paid plan.

## 6. Remaining Uncertainties
- Live verification of `huggingface.co/pricing` and `huggingface.co/docs/hub/billing` outside the offline sandbox.
- Whether Modal Starter provides an enforceable hard stop at `$0` overage.
- Measured CPU/RAM/FPS numbers on any candidate cloud host.
