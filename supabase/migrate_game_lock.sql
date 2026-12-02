-- ============================================================================
-- MIGRATION: CASES CLOSED UNTIL ADMIN UNLOCKS (PER-TEAM OR ALL TEAMS)
-- ============================================================================
-- Run this in your Supabase Dashboard -> SQL Editor -> New Query.
-- Adds per-team game_unlocked flag and puts the event in standby (cases closed)
-- until Admin clicks "Unlock Game for All Teams" or unlocks a specific squad.
-- ============================================================================

ALTER TABLE IF EXISTS public.users
    ADD COLUMN IF NOT EXISTS game_unlocked BOOLEAN NOT NULL DEFAULT FALSE;

-- Close cases globally until Admin opens the event
UPDATE public.event_settings
SET is_active = FALSE
WHERE id = 1;

-- Ensure service_role retains full access
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
