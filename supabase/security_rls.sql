-- ============================================================================
-- SECURITY HARDENING: ENABLE ROW-LEVEL SECURITY (RLS) ON ALL PUBLIC TABLES
-- ============================================================================
-- Run this in your Supabase Dashboard -> SQL Editor -> New Query.
-- This blocks any direct public/anon key access to your tables while allowing
-- your FastAPI backend (which uses the server-side service_role key) full access.
-- ============================================================================

ALTER TABLE IF EXISTS public.event_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.tracks ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.clues ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.minigames ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.team_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.photo_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.final_accusations ENABLE ROW LEVEL SECURITY;

-- Revoke direct anon/authenticated access so all reads & writes go through our
-- authenticated FastAPI backend (which enforces RBAC, rate limits, and validation).
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
