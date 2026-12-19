# Open-Source Integration Guide

Because this environment blocked `github.com` cloning (`schannel: SEC_E_UNTRUSTED_ROOT`), no upstream repositories were cloned into `../surakshaedge-research/` and no new dependencies were installed. Follow these exact steps once network/SSL access is available:

## 1. Clone Research Repositories Outside SurakshaEdge

```powershell
New-Item -ItemType Directory -Force -Path ..\surakshaedge-research | Out-Null
Set-Location ..\surakshaedge-research

git clone --depth 1 https://github.com/roboflow/supervision.git
git clone --depth 1 https://github.com/PyAV-Org/PyAV.git
git clone --depth 1 https://github.com/cvat-ai/cvat.git
git clone --depth 1 https://github.com/voxel51/fiftyone.git
git clone --depth 1 https://github.com/blakeblackshear/frigate.git
```

Never commit cloned repositories into `surakshaedge/`.

## 2. Complete the Source & License Audit

For each cloned repository, inspect:
- `LICENSE`, `NOTICE`, and third-party notices.
- `git log -1 --format="%H %ci %s"` (record commit SHA and maintenance date).
- `pyproject.toml` / `setup.py` / `requirements*.txt` for Python 3.13.3 + `numpy>=2.5` + `opencv-python>=5.0` conflicts.

Update `docs/OPEN_SOURCE_INTEGRATION_AUDIT.md` and `docs/OPEN_SOURCE_LICENSE_REGISTER.md` with the verified facts.

## 3. Prioritized Evaluation Order

1. **Supervision (optional edge-only extra):** Test installing in an isolated venv with `numpy==2.5.3` and `opencv-python==5.0.0`. Benchmark frame-annotation overhead before wrapping in `edge/pipeline.py`.
2. **PyAV (optional media-inspection extra):** Test Windows Python 3.13 wheel availability and FFmpeg build flags (`LGPL` vs `GPL`). Benchmark decode latency and A/V PTS accuracy against `edge/ingest.py`.
3. **CVAT (external service):** Deploy separately via Docker behind auth/TLS. Build an export-to-staging script that enforces consent, licence, and human-adjudication gates before any label can enter `eval/`.
4. **FiftyOne (isolated offline dev venv):** Install in a dedicated virtualenv outside SurakshaEdge runtime dependencies. Use read-only on exported snapshots for duplicate and error analysis.
5. **Frigate (architecture reference only):** Review capture-loop pacing and retention logic only; do not install or embed.
