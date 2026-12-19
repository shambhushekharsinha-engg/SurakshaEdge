# SurakshaEdge — Final Release Consolidation & UI Testing Handoff

## 1. Five Audited Repository Decisions
| Repository | Commit | Decision |
|---|---|---|
| **Supervision** | `293d9223` | Optional adapter (`edge/supervision_adapter.py`) with OpenCV fallback; no duplicate detector |
| **PyAV** | `b7828037` | Optional adapter (`edge/pyav_adapter.py`) with OpenCV fallback; video uploads compatible |
| **CVAT** | `f67217a1` | Deferred / external service only; human review & approval states preserved |
| **FiftyOne** | `39b19ec6` | Deferred / optional offline QA only; never mandatory for live webcam |
| **Frigate** | `aa063a28` (`MIT`) | Architecture reference only; existing Mission Control & incident DB retained |

## 2. Preserved Fall Evaluation Evidence
- **Phase 0.28/0.29 tuning subset (`10` FALL + `10` ADL `cam0`)**:
  - Phase 0.28 (`results/ur_fall_phase028_fall_detector.json`): `TP=10, FP=5, FN=0, TN=5` (`recall=100%`, `spec=50%`, `fpr=50%`)
  - Phase 0.29 (`results/ur_fall_phase029_fall_detector.json`): `TP=10, FP=1, FN=0, TN=9` (`recall=100%`, `spec=90%`, `fpr=10%`) — *tuning subset only, not an independent benchmark*
- **Phase 0.30 held-out set (`20` FALL + `30` ADL `cam0`, `results/ur_fall_phase030_heldout.json`)**:
  - **`TP=15, FP=8, FN=5, TN=22`** | **`recall=75.0%`** | **`spec=73.33%`** | **`fpr=26.67%`** | **`precision=65.22%`**
- **Two-person struggle `K_t` thresholds**: Unchanged.

## 3. Incomplete Connections & Known Limitations
- `SinglePersonFallDetector` is implemented and evaluated offline, **not** yet invoked inside the live webcam loop.
- Live webcam stream (`GET /api/webcam/stream`) is **video-only** (`audio_available: false`); live webcam audio fusion is **not** implemented.
- Independent `MIVIA_DB4_dist/testing/` (`232` WAVs) evaluation remains pending.
- Production `models/audio_cnn.onnx` preserved untouched.
- Local demo mode does not enforce auth unless `SURAKSHA_API_TOKEN` is set.

## 4. UI Testing Startup & Access
```powershell
cd C:\SurakshaEdge\surakshaedge
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
- **Dashboard**: `http://127.0.0.1:8000` (or `http://localhost:8000`)
- **Health / Readiness**: `GET /health`, `GET /api/mission-control/readiness`
- **Webcam Status / Stream**: `GET /api/webcam/status`, `GET /api/webcam/stream`
- **WebSockets**: `ws://127.0.0.1:8000/ws/alerts`, `ws://127.0.0.1:8000/stream/status`
- **Optional Auth Env**: `$env:SURAKSHA_API_TOKEN="<token>"`

## 5. UI Test Scope (20 Cases — Not Yet Executed)
1. Dashboard loading & navigation | 2. Responsive layout | 3. Webcam connect/disconnect | 4. Live video display | 5. Live score updates | 6. Advisory & red-alert display | 7. Camera unavailable state | 8. Model unavailable state | 9. Mission Control modal | 10. Incident creation & history | 11. Incident details & evidence | 12. Incident resolution | 13. Video upload inspection | 14. URL validation & SSRF block | 15. WebSocket reconnection | 16. Session reset | 17. Error notifications | 18. Browser refresh recovery | 19. Auth & HTTP 401/WS 1008 | 20. Long-running stability.
