# SurakshaEdge Supabase Foundation (Phase 2.3A)

> **Status:** Migration SQL prepared only. **Not executed** against any live Supabase project.

## Evidence Storage Bucket (`suraksha-evidence`)
- **Visibility:** **Private** (public access disabled).
- **Default Policy:** Live webcam monitoring remains **volatile RAM, zero disk writes**. No raw camera footage is uploaded automatically.
- **Access:** Authenticated, authorized requests only via short-lived **signed URLs** (5–15 min TTL) issued by the FastAPI server using its server-side `SUPABASE_SERVICE_ROLE_KEY`.
- **Never** expose `SUPABASE_SERVICE_ROLE_KEY` or `DATABASE_URL` in Vercel or browser code.
