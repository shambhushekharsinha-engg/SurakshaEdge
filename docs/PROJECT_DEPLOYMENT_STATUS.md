# SurakshaEdge — Project Deployment Status

- **Local Source (`main`):** Phase 2.9 consolidation (ahead of `origin/main`, **not pushed**).
- **Public Vercel Frontend:** `https://surkashaedge.vercel.app/` (Hobby, `$0/mo`, live & verified with ngrok backend — does **not** yet include Phase 2.8 `#p28-truth-strip`).
- **ngrok Free Tunnel:** `https://limeade-effective-silver.ngrok-free.dev` (`in`, `20ms` latency, forwards to `http://127.0.0.1:8000`).
- **Supabase (`SurakshaEdge-Staging`, `wagrjftiwtegoukvfyud`):** Free tier (`$0/mo`), `public.incidents` & `public.incident_transitions` with fail-closed RLS, private `suraksha-evidence` bucket. **Not** active backend writer yet.
- **AWS EC2 Reserve:** `i-018a02fe7ba3cfa0c` (`t3.medium`, `us-east-1`, 20 GB `gp3` EBS) — **`stopped`** (`$0/hr` compute while stopped).
- **Future Approval Required Before:** Git push to `origin/main`, Vercel redeploy, EC2 start, or Supabase writer cutover.
