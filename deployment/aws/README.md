# SurakshaEdge — AWS Demo-Only EC2 Package (Phase 2.3A)

> **Status:** Tooling prepared only. **No AWS resources launched.**
> **Target Instance:** EC2 `t3.medium` (x86_64, 2 vCPU, 4 GB RAM, 20 GB EBS `gp3`, CPU inference only).
> **GPU Out of Scope:** `g4dn.xlarge` is explicitly excluded until CPU benchmarks + separate approval.

## AWS Credit Verification Checklist (Before Launching)
Credits expiring **September 2027** — verify in AWS Billing & Cost Management:
1. Current available credit balance and exact expiration date.
2. Eligible services and regions (confirm EC2 `t3.medium`, EBS `gp3`, public IPv4, and data egress coverage).
3. Whether any charges fall outside the credit program.
4. Credit reporting delay (do not assume instant balance updates).

## Budget Controls
- Configure **AWS Budget alerts** (e.g., \$5 and \$10/month). Note: alerts **notify only** — they are not hard spending caps.
- Always run `stop.ps1` immediately after each demo session.
- Inspect attached EBS volumes and public IPv4 allocations after stopping.

## Security Rules
- **No** AWS access keys in Git.
- **No** SSH open to `0.0.0.0/0` (prefer AWS Systems Manager Session Manager).
- Use least-privilege IAM roles and HTTPS/WSS termination in front of FastAPI.
- Keep `SUPABASE_SERVICE_ROLE_KEY` server-side only.

## Compatibility Notes (`t3.medium`, x86_64)
- Models: `models/yolov8n-pose.pt` (~6.5 MB) and `models/audio_cnn.onnx` (~110 KB).
- Python + PyTorch + Ultralytics + OpenCV headless fit on x86_64; monitor RAM closely on 4 GB and do not claim real-time FPS until physically benchmarked.
