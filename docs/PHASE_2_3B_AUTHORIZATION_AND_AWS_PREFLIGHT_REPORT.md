# SurakshaEdge Phase 2.3B — Supabase Authorization & AWS Credit Preflight Report

> **Decision:** `PARTIAL PASS`
> *(Fail-closed RLS verified statically; auth audit complete. Manual AWS credit balance verification, Supabase live integration testing, and explicit EC2 launch approval remain pending.)*

## 1. Git State
- **Branch:** `feature/phase023-hybrid-deployment-foundation` (not merged, not pushed)
- **Starting SHA:** `d9589b1` (base `main` @ `0ef767f`)
- **Final SHA:** recorded in the commit containing this report
- **Protected files:** Untouched (`eval/labels.csv`, `results/field_soak_report.json`, `results/eval_val.json`, `data/mission_control_incidents.db`, `results/ur_fall_*.json`, all model weights).

## 2. Authentication Model Findings (`api/auth_guard.py`)
- Current backend uses a **single shared secret** (`SURAKSHA_API_TOKEN`) checked via `hmac.compare_digest` for HTTP (`verify_deployment_token`) and WebSockets (`verify_websocket_token`).
- When `SURAKSHA_API_TOKEN` is unset, it returns `"local_demo"` (development only).
- **No per-user identity, organization/team membership, or operator vs. admin role model** currently exists in `api/auth_guard.py` or the SQLite incident schema.

## 3. Ownership Model & Supabase RLS Decision
- Because no user/organization ownership model exists yet, `supabase/migrations/001_initial_incidents.sql` is intentionally kept **fail-closed**:
  - `ENABLE ROW LEVEL SECURITY` on `public.incidents` and `public.incident_transitions`.
  - **Zero** permissive `CREATE POLICY` statements for `anon` or arbitrary `authenticated` users.
  - Server-side `service_role` (FastAPI) remains the sole access path until per-user/org ownership is implemented.
- **Evidence storage:** `suraksha-evidence` remains private with signed URLs only.

## 4. Test & Lint Results
- `python -m pytest surakshaedge/tests/unit/test_phase023b_supabase_rls_static.py surakshaedge/tests/unit/test_phase023a_cors.py -v` → **`7 passed in 0.30s`**
- `python -m ruff check surakshaedge/api/auth_guard.py surakshaedge/api/cors_config.py surakshaedge/tests/unit/test_phase023b_supabase_rls_static.py surakshaedge/tests/unit/test_phase023a_cors.py` → **`All checks passed!`**
- Live Supabase DB RLS integration test: **`PENDING`** (requires live Supabase project; not executed in Phase 2.3B).

## 5. AWS Credit Checklist & `us-east-1` Estimate
- **Credit balance / Sep 2027 expiration / eligible services & regions:** **`PENDING MANUAL USER VERIFICATION`** in AWS Billing (no credit balance invented).
- **Demo-only estimate (`us-east-1`, 1 × EC2 `t3.medium`, 20 hrs/mo, 20 GB EBS `gp3`):**
  - Compute: `20 hrs × $0.0416/hr` = **~\$0.83/mo** (plus idle EBS `20 GiB × $0.08` = **~\$1.60/mo**, plus IPv4/egress ≈ **~\$4–\$5/mo** total).
  - Budget alerts recommended at **\$5** and **\$10** (notifications only — **not** hard spending caps).

## 6. Remaining Blockers & EC2 Launch Readiness
- **Not yet ready for EC2 launch** until the user:
  1. Verifies AWS credit balance, expiration, and eligible services/regions in AWS Billing.
  2. Sets \$5 and \$10 AWS Budget alerts.
  3. Explicitly approves launching a single `t3.medium` (x86_64 CPU) instance.
