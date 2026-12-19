-- SurakshaEdge Phase 2.3A — Initial Supabase PostgreSQL Migration
-- DO NOT EXECUTE against a live Supabase project until ownership policies are reviewed.
-- Preserves SQLite incident semantics from data/mission_control_incidents.db.

CREATE TABLE IF NOT EXISTS public.incidents (
    incident_id TEXT PRIMARY KEY,
    camera_id TEXT,
    zone_id TEXT,
    risk_tier TEXT NOT NULL CHECK (risk_tier IN ('ALERT', 'ADVISORY', 'UNCERTAIN', 'NONE')),
    status TEXT NOT NULL DEFAULT 'OPEN',
    k_score DOUBLE PRECISION,
    s_score DOUBLE PRECISION,
    fusion_score DOUBLE PRECISION,
    source_type TEXT,
    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
    owner_user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    event_ts TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incidents_status_created
    ON public.incidents (status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_incidents_source_event_ts
    ON public.incidents (camera_id, event_ts DESC);

CREATE TABLE IF NOT EXISTS public.incident_transitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id TEXT NOT NULL REFERENCES public.incidents(incident_id) ON DELETE CASCADE,
    from_state TEXT,
    to_state TEXT NOT NULL,
    actor_user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    reason TEXT,
    transitioned_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enable Row Level Security (Fail-Closed by default: zero anonymous/public access)
ALTER TABLE public.incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_transitions ENABLE ROW LEVEL SECURITY;

-- Note: No permissive SELECT/INSERT/UPDATE/DELETE policies are granted to anon or
-- arbitrary authenticated users here. Only server-side service_role (FastAPI) has
-- access until the application's operator/admin ownership model is wired in Phase 2.3B.

-- Rollback:
-- DROP TABLE IF EXISTS public.incident_transitions;
-- DROP TABLE IF EXISTS public.incidents;
