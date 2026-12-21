# SurakshaEdge — Project Architecture

```mermaid
flowchart LR
  Browser["Operator Browser"] -->|"HTTPS"| Vercel["Vercel Hobby (dashboard/)"]
  Browser -->|"HTTPS / WSS"| Ngrok["ngrok Free (limeade-effective-silver.ngrok-free.dev)"]
  Ngrok -->|"Loopback 127.0.0.1:8000"| API["FastAPI (api/main.py)"]
  API --> SQLite["SQLite (data/mission_control_incidents.db)"]
  API -.->|"Provisioned, not active writer"| Supa["Supabase PostgreSQL + Private suraksha-evidence"]
  API -.->|"Demo reserve (stopped)"| EC2["AWS EC2 t3.medium (i-018a02fe7ba3cfa0c)"]
```

- **Frontend Config:** `dashboard/config.js` (`SURAKSHA_CONFIG`, `resolveApiUrl`, `resolveWsUrl`, `isValidNgrokDevUrl`) + `apiFetch()` central wrapper.
- **Runtime Truthfulness:** `#p28-truth-strip` derives `API`, `MODEL`, `WEBCAM AUDIO`, and `INCIDENT STORE` dynamically from `/health` and `/api/webcam/status`.
- **Privacy:** Volatile RAM webcam default (`raw_footage_persisted: false`); zero secrets in frontend code.
