# Open-Source License Register

**SurakshaEdge Project License:** `AGPL-3.0` (see `pyproject.toml` and `LICENSE`)
**Last Updated:** 2026-12-19

> **Verification Status:** All five candidate repositories (`supervision`, `PyAV`, `cvat`, `fiftyone`, and `frigate`) are cloned in `C:\SurakshaEdge\surakshaedge-research\` and their top-level `LICENSE*` files, commit SHAs, and packaging metadata have been verified locally.

| Component | Upstream Repository | Commit SHA / Version | Verified License | Integration Mode | AGPL-3.0 Compatibility | Verification Status |
| --- | --- | --- | --- | --- | --- | --- |
| Supervision | `https://github.com/roboflow/supervision` | `293d922` (`0.34.1`) | MIT (`LICENSE.md`) | Deferred optional library | Compatible (note transitive `av>=15.1`) | Top-level `LICENSE.md` verified |
| PyAV | `https://github.com/PyAV-Org/PyAV` | `b782803` (`20.0.0pre0`) | BSD-3-Clause (`LICENSE.txt`) | Deferred optional library | Compatible (verify FFmpeg LGPL/GPL wheel flags) | Top-level `LICENSE.txt` verified |
| CVAT | `https://github.com/cvat-ai/cvat` | `f67217a` (HEAD) | MIT (`LICENSE`) | External service (not bundled) | Compatible (separate service boundary) | Top-level `LICENSE` verified |
| FiftyOne | `https://github.com/voxel51/fiftyone` | `39b19ec` (`1.23.0`) | Apache-2.0 (`LICENSE`) | Isolated offline dev tool | Not bundled in runtime (note `fiftyone-db` / MongoDB) | Top-level `LICENSE` verified |
| Frigate | `https://github.com/blakeblackshear/frigate` | `aa063a28da370fd4ef6951ed36f22256fec2be2a` | `MIT` (`LICENSE`, verified `2026-12-17`) | Architecture reference only | N/A (no code copied) | Verified locally |

## Compliance Rules

1. **No blind copying:** Do not copy source files from any external repository without first inspecting its `LICENSE` and third-party `NOTICE` files.
2. **No embedded GPL/SSPL surprises:** If PyAV is installed in production images, record whether its bundled FFmpeg was compiled with `--enable-gpl` / `--enable-nonfree`. If FiftyOne is used offline, keep it in an isolated virtualenv outside deployment images.
3. **Preserve attribution:** Any future accepted library addition must be recorded in this register with its exact pinned version, license SPDX identifier, and SHA/release tag.
