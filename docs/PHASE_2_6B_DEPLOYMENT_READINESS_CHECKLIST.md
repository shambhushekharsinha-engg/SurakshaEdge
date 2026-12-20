# SurakshaEdge Phase 2.6B — Deployment Readiness Checklist

| Section | Item | Status | Notes |
|---|---|---|---|
| **Git Baseline** | Branch `main` at starting SHA `3207948` | `PASS` | Ahead of `origin/main` by 7 local commits (not pushed) |
| **Phase 2.6A Audit** | FastAPI systemd binds exclusively to `127.0.0.1:8000` | `PASS` | Verified in `deployment/aws/surakshaedge-api.service.example` |
| **Phase 2.6A Audit** | Backend env example uses placeholders only | `PASS` | Verified in `deployment/aws/env.backend.example` |
| **Phase 2.6A Audit** | Frontend config example exposes public values only | `PASS` | Verified in `deployment/aws/vercel-config.example.js` |
| **ngrok Verification** | Free account exists & Free plan active | `NOT_VERIFIED` | Requires manual user confirmation |
| **ngrok Verification** | Assigned `.ngrok-free.app` / `.ngrok-free.dev` domain | `NOT_VERIFIED` | Do not invent; record only after user confirms |
| **AWS Credit Check** | Exact credit balance (`$207.59` user-reported) & Sep 2027 expiry | `NOT_VERIFIED` | Confirm in AWS Billing → Credits |
| **AWS Credit Check** | Credit eligibility for EC2, EBS, public IPv4 & egress | `NOT_VERIFIED` | Confirm in AWS Billing → Credits |
| **EC2 Resources** | Instance `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`) state | `NOT_VERIFIED` | Previously stopped; verify before launch |
| **Budget Alerts** | Alerts configured (`$5`/`$10` notifications only, not hard caps) | `NOT_VERIFIED` | Alerts do not block overage charges |
| **Vercel Runtime** | `window.__SURAKSHA_CONFIG__` injected with live ngrok URL | `BLOCKED` | Waiting on assigned ngrok dev domain |
| **Auth & CORS** | Strict `CORS_ALLOWED_ORIGINS`, `Authorization`, `ngrok-skip-browser-warning` | `PASS` | Verified offline via `pytest` + `OPTIONS` preflight |
| **Local Fallback** | Localhost `http://localhost:8000` / webcam preserved | `PASS` | Verified offline |
| **Teardown** | Stop EC2 immediately after demo via `deployment/aws/stop.ps1` | `PASS` | Script ready; requires manual execution after test |
