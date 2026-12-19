# Open-Source Integration Test Report

**Branch:** `feature/open-source-research-integration`
**Base Commit:** `f38599c9025fd9911994ab321ba0c594c127d1c8`
**Date:** 2026-12-19
**Environment:** Windows, Python 3.13.3, CPU-only (`torch 2.13.0+cpu`, `cv2 5.0.0`, `ultralytics 8.4.92`)

## Code & Dependency Changes

- **New runtime dependencies added:** None (`supervision`, `av`, and `fiftyone` remain deferred / isolated and were not installed into the SurakshaEdge runtime).
- **Upstream repositories locally inspected in `C:\SurakshaEdge\surakshaedge-research\`:**
  - `supervision` (`293d922`, `0.34.1`, MIT)
  - `PyAV` (`b782803`, `20.0.0pre0`, BSD-3-Clause)
  - `cvat` (`f67217a`, HEAD, MIT)
  - `fiftyone` (`39b19ec`, `1.23.0`, Apache-2.0)
  - `frigate` — **NOT CLONED** (missing from `C:\SurakshaEdge\surakshaedge-research\`)
- **Application code modified:** None (documentation-only audit update).
- **Documentation updated:**
  - `docs/OPEN_SOURCE_INTEGRATION_AUDIT.md`
  - `docs/OPEN_SOURCE_LICENSE_REGISTER.md`
  - `docs/OPEN_SOURCE_ARCHITECTURE.md`
  - `docs/OPEN_SOURCE_INTEGRATION_GUIDE.md`
  - `docs/OPEN_SOURCE_TEST_REPORT.md`

## Verification Results (Baseline Unmodified Runtime)

| Check | Command | Result |
| --- | --- | --- |
| Ruff lint | `python -m ruff check .` | `All checks passed!` (exit 0) |
| Full pytest suite | `python -m pytest -q --no-header` | `166 passed in 47.60s` (process teardown exit `-1073741816` / `0xC0000008` after summary) |

## Not Executed / Pending

- Cloning and audit of `blakeblackshear/frigate` (not present in `C:\SurakshaEdge\surakshaedge-research\`).
- Supervision / PyAV unit, integration, regression, and before/after performance benchmarks (packages not installed).
- Hardware GPU / live RTSP camera soak tests (not executed in this session).
- CVAT Docker deployment and FiftyOne offline virtualenv checks (external services not available).

No unavailable tests or benchmarks have been marked as passed or fabricated.
