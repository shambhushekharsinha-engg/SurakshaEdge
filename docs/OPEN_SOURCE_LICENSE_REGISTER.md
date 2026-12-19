# Open-Source License Register

**SurakshaEdge Project License:** `AGPL-3.0` (see `pyproject.toml` and `LICENSE`)
**Last Updated:** 2026-12-19

> **Verification Status:** None of the five candidate repositories could be cloned in this environment due to SSL interception (`SEC_E_UNTRUSTED_ROOT`). Exact third-party `NOTICE` / `LICENSE` file hashes and transitive dependency licenses MUST be verified from the cloned repositories before any code is copied or dependency is added to `pyproject.toml` or `requirements.txt`.

| Component | Upstream Repository | Expected License | Integration Mode | AGPL-3.0 Compatibility | Verification Status |
| --- | --- | --- | --- | --- | --- |
| Supervision | `https://github.com/roboflow/supervision` | MIT | Deferred optional library | Compatible | Pending online `LICENSE` check |
| PyAV | `https://github.com/PyAV-Org/PyAV` | BSD-3-Clause (+ FFmpeg LGPL/GPL build) | Deferred optional library | Compatible (verify FFmpeg build flags & notices) | Pending online `LICENSE` + wheel check |
| CVAT | `https://github.com/cvat-ai/cvat` | MIT | External service (not bundled) | Compatible (separate service boundary) | Pending online `LICENSE` check |
| FiftyOne | `https://github.com/voxel51/fiftyone` | Apache-2.0 (+ bundled MongoDB SSPL note) | Isolated offline dev tool | Not bundled in runtime | Pending online `LICENSE` + DB binary check |
| Frigate | `https://github.com/blakeblackshear/frigate` | MIT | Architecture reference only | N/A (no code copied) | Pending online `LICENSE` check |

## Compliance Rules

1. **No blind copying:** Do not copy source files from any external repository without first inspecting its `LICENSE` and third-party `NOTICE` files.
2. **No embedded GPL/SSPL surprises:** If PyAV is installed in production images, record whether its bundled FFmpeg was compiled with `--enable-gpl` / `--enable-nonfree`. If FiftyOne is used offline, keep it in an isolated virtualenv outside deployment images.
3. **Preserve attribution:** Any future accepted library addition must be recorded in this register with its exact pinned version, license SPDX identifier, and SHA/release tag.
