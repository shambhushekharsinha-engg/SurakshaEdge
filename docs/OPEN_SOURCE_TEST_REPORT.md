# Open-Source Integration Test Report

**Branch:** `feature/open-source-research-integration`
**Base Commit:** `f38599c9025fd9911994ab321ba0c594c127d1c8`
**Date:** 2026-12-19
**Environment:** Windows, Python 3.13.3, CPU-only (`torch 2.13.0+cpu`, `cv2 5.0.0`, `ultralytics 8.4.92`)

## Code & Dependency Changes

- **New runtime dependencies added:** None (`supervision`, `av`, `fiftyone` could not be cloned/installed due to SSL interception `SEC_E_UNTRUSTED_ROOT`).
- **Application code modified:** None (no unverified external code copied or integrated).
- **Documentation added:**
  - `docs/OPEN_SOURCE_INTEGRATION_AUDIT.md`
  - `docs/OPEN_SOURCE_LICENSE_REGISTER.md`
  - `docs/OPEN_SOURCE_ARCHITECTURE.md`
  - `docs/OPEN_SOURCE_INTEGRATION_GUIDE.md`
  - `docs/OPEN_SOURCE_TEST_REPORT.md`

## Verification Results (Baseline Unmodified Runtime)

| Check | Command | Result |
| --- | --- | --- |
| Ruff lint | `python -m ruff check .` | `All checks passed!` (exit 0) |
| Full pytest suite | `python -m pytest -q --no-header` | `166 passed in 30.11s` (exit 0) |

## Not Executed / Pending Online Access

- Cloning and line-by-line audit of upstream repositories in `../surakshaedge-research/` (blocked by `SEC_E_UNTRUSTED_ROOT`).
- Supervision / PyAV unit, integration, regression, and before/after performance benchmarks (packages not installed).
- Hardware GPU / live RTSP camera soak tests (not executed in this session).
- CVAT Docker deployment and FiftyOne offline virtualenv checks (external services not available).

No unavailable tests or benchmarks have been marked as passed or fabricated.
