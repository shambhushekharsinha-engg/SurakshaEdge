# SurakshaEdge — Major Release Baseline (Phases 0.15–0.20)

- **Starting Branch**: `feature/phase014-supervision-pyav`
- **Starting SHA**: `e4b3a69`
- **Local `main`**: `fdfbbaf`
- **Protected User Files**: `eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db` (uncommitted & preserved)
- **Existing Architecture**:
  - FastAPI backend (`api/main.py`, `api/mission_control.py`, `api/webcam.py`)
  - Dashboard (`dashboard/index.html`)
  - Edge inference (`edge/pose.py`, `edge/kinematics.py`, `edge/audio.py`, `edge/fusion.py`)
  - Optional adapters (`edge/supervision_adapter.py`, `edge/pyav_adapter.py`)
  - Evaluation & governance (`eval/*`, Phases 0.1–0.11B)
- **Baseline Tests**: `168 passed` (`ruff check .` clean)
