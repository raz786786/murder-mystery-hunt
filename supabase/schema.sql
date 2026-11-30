-- ============================================================================
-- MURDER MYSTERY SOCIETY HUNT — SUPABASE POSTGRESQL SCHEMA & SEED DATA
-- ============================================================================
-- Run this entire script in your Supabase Dashboard -> SQL Editor -> New Query.
-- It creates all required tables, indexes, storage buckets, and a ready-to-play
-- 4-clue Murder Mystery ("The Crimson Gala") that you can customize in Admin.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ----------------------------------------------------------------------------
-- 1. EVENT SETTINGS (Singleton row id = 1)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.event_settings (
    id INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    event_title TEXT NOT NULL DEFAULT 'The Crimson Gala — Society Murder Mystery',
    event_subtitle TEXT NOT NULL DEFAULT 'Uncover the killer before the clock runs out.',
    join_code TEXT NOT NULL DEFAULT 'NOIR2026',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    final_suspect TEXT NOT NULL DEFAULT 'Dr. Julian Vance',
    final_weapon TEXT NOT NULL DEFAULT 'Poisoned Chalice',
    final_location TEXT NOT NULL DEFAULT 'Grand Library',
    final_secret_code TEXT NOT NULL DEFAULT 'CRIMSON-7',
    final_bonus_points INTEGER NOT NULL DEFAULT 1000,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 2. USERS (Both Admin organizers & competing Teams)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'team')),
    team_name TEXT,
    members TEXT, -- Comma-separated team member names
    total_points INTEGER NOT NULL DEFAULT 0,
    is_eliminated BOOLEAN NOT NULL DEFAULT FALSE,
    eliminated_at TIMESTAMPTZ,
    last_scored_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_role_points ON public.users (role, is_eliminated, total_points DESC);

-- ----------------------------------------------------------------------------
-- 3. CLUES (Interconnected Murder Mystery Stages)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.clues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_index INTEGER NOT NULL UNIQUE,
    code_name TEXT NOT NULL,              -- e.g. "CASE FILE #01"
    title TEXT NOT NULL,                  -- e.g. "The Shattered Glass"
    briefing_text TEXT NOT NULL,          -- Shown BEFORE minigame is solved
    revealed_clue_text TEXT NOT NULL,     -- Shown AFTER minigame is solved (leads to physical clue/witness)
    location_hint TEXT NOT NULL,          -- Physical campus location hint
    faculty_contact_hint TEXT DEFAULT '', -- Optional: Name/hint of faculty or organizer acting as witness
    requires_photo_proof BOOLEAN NOT NULL DEFAULT TRUE,
    photo_prompt TEXT NOT NULL DEFAULT 'Take a team selfie with the physical clue or witness to verify.',
    base_points INTEGER NOT NULL DEFAULT 500,
    min_points INTEGER NOT NULL DEFAULT 100,
    decay_per_min INTEGER NOT NULL DEFAULT 5,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 4. MINIGAMES (1-to-1 or linked to each clue)
--    type = 'trivia' | 'photo_match' | 'pin_code'
--    config JSONB structure:
--      trivia:      { "pass_score": 2, "questions": [{ "id": "q1", "question": "...", "options": [...], "correct_index": 1 }] }
--      photo_match: { "prompt": "...", "items": [{ "id": "p1", "name": "...", "image_url": "...", "is_correct": true }] }
--      pin_code:    { "prompt": "...", "secret_pin": "4829", "hint": "Ask Prof. Ahmed..." }
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.minigames (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    clue_id UUID NOT NULL REFERENCES public.clues(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('trivia', 'photo_match', 'pin_code')),
    title TEXT NOT NULL,
    instructions TEXT NOT NULL,
    config JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (clue_id)
);

-- ----------------------------------------------------------------------------
-- 5. TEAM PROGRESS (Tracks timing & unlock state per team per clue)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.team_progress (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    clue_id UUID NOT NULL REFERENCES public.clues(id) ON DELETE CASCADE,
    unlocked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    minigame_solved_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    points_awarded INTEGER NOT NULL DEFAULT 0,
    UNIQUE (team_id, clue_id)
);

CREATE INDEX IF NOT EXISTS idx_team_progress_team ON public.team_progress (team_id);

-- ----------------------------------------------------------------------------
-- 6. PHOTO SUBMISSIONS (Team proof photos awaiting manual Admin review)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.photo_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    clue_id UUID NOT NULL REFERENCES public.clues(id) ON DELETE CASCADE,
    image_url TEXT NOT NULL,
    caption TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    admin_note TEXT DEFAULT '',
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ,
    reviewed_by UUID REFERENCES public.users(id)
);

CREATE INDEX IF NOT EXISTS idx_photo_submissions_status ON public.photo_submissions (status, submitted_at ASC);

-- ----------------------------------------------------------------------------
-- 7. FINAL ACCUSATIONS (Interconnected finale deduction)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.final_accusations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    suspect TEXT NOT NULL,
    weapon TEXT NOT NULL,
    location TEXT NOT NULL,
    secret_code TEXT DEFAULT '',
    is_correct BOOLEAN NOT NULL DEFAULT FALSE,
    points_awarded INTEGER NOT NULL DEFAULT 0,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 8. STORAGE BUCKETS (For Team Proof Photos & Famous Personality Assets)
-- ----------------------------------------------------------------------------
INSERT INTO storage.buckets (id, name, public)
VALUES ('clue-proofs', 'clue-proofs', true)
ON CONFLICT (id) DO NOTHING;

INSERT INTO storage.buckets (id, name, public)
VALUES ('minigame-assets', 'minigame-assets', true)
ON CONFLICT (id) DO NOTHING;

-- Allow public read access to uploaded images (backend uploads via service_role key)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE policyname = 'Public read clue-proofs' AND tablename = 'objects'
    ) THEN
        CREATE POLICY "Public read clue-proofs" ON storage.objects
            FOR SELECT USING (bucket_id IN ('clue-proofs', 'minigame-assets'));
    END IF;
END $$;

-- ----------------------------------------------------------------------------
-- 9. SEED DATA — "THE CRIMSON GALA" MURDER MYSTERY
-- ----------------------------------------------------------------------------
INSERT INTO public.event_settings (
    id, event_title, event_subtitle, join_code, is_active,
    final_suspect, final_weapon, final_location, final_secret_code, final_bonus_points
) VALUES (
    1,
    'The Crimson Gala — Murder Mystery Hunt',
    'Lord Alistair Blackwood was found dead at midnight. Follow the trail, interrogate witnesses, and unmask the killer.',
    'NOIR2026',
    TRUE,
    'Dr. Julian Vance',
    'Poisoned Chalice',
    'Grand Library',
    'CRIMSON-7',
    1000
) ON CONFLICT (id) DO NOTHING;

-- Seed 4 interconnected clues (only if clues table is empty)
DO $$
DECLARE
    c1 UUID := gen_random_uuid();
    c2 UUID := gen_random_uuid();
    c3 UUID := gen_random_uuid();
    c4 UUID := gen_random_uuid();
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.clues) THEN
        -- CLUE 1: Trivia / General Knowledge
        INSERT INTO public.clues (
            id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            c1, 1, 'CASE FILE #01', 'The Midnight Toast',
            'Lord Blackwood collapsed moments after raising his silver goblet at the gala. Forensics found traces of a rare botanical toxin — unlock the toxicology report by proving your detective instincts.',
            'Toxicology confirms the poison was slipped into a chaliced drink in the Grand Library. A torn guest list points to the Main Courtyard noticeboard. Find the crimson envelope marked #01.',
            'Main Courtyard — Near the Noticeboard Pillar',
            '',
            TRUE,
            'Upload a team selfie holding the Crimson Envelope #01 found at the Main Courtyard.',
            500, 150, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            c1, 'trivia', 'Forensic Intelligence Check',
            'Answer at least 2 out of 3 questions correctly to unseal the toxicology dossier.',
            '{
                "pass_score": 2,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which fictional detective famously resides at 221B Baker Street?",
                        "options": ["Hercule Poirot", "Sherlock Holmes", "Philip Marlowe", "Benoit Blanc"],
                        "correct_index": 1
                    },
                    {
                        "id": "q2",
                        "question": "Which element has the chemical symbol Hg and was historically called quicksilver?",
                        "options": ["Arsenic", "Cyanide", "Mercury", "Lead"],
                        "correct_index": 2
                    },
                    {
                        "id": "q3",
                        "question": "Who authored the classic murder mystery novel \"Murder on the Orient Express\"?",
                        "options": ["Agatha Christie", "Arthur Conan Doyle", "Edgar Allan Poe", "Dan Brown"],
                        "correct_index": 0
                    }
                ]
            }'::jsonb
        );

        -- CLUE 2: Famous Personality Photo Match
        INSERT INTO public.clues (
            id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            c2, 2, 'CASE FILE #02', 'The Gallery of Suspects',
            'Security footage caught a shadowy figure admiring portraits of famous historical minds right before the blackout. Identify the exact personalities referenced in the victim''s ciphered diary.',
            'Behind the portrait frame, investigators discovered a keycard stamped "FACULTY ARCHIVE". The killer has medical training and goes by the title "Doctor". Proceed to the Science Wing lobby and locate the red ribbon.',
            'Science Wing — Ground Floor Lobby',
            '',
            TRUE,
            'Upload a team photo standing beside the Red Ribbon marker in the Science Wing lobby.',
            600, 150, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            c2, 'photo_match', 'Portrait Lineup Identification',
            'Select BOTH Nobel Prize–winning scientists from the suspect gallery below to decode the diary.',
            '{
                "prompt": "Select the 2 Nobel Prize-winning physicists/chemists from the gallery:",
                "items": [
                    {
                        "id": "p1",
                        "name": "Albert Einstein",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d3/Albert_Einstein_Head.jpg/400px-Albert_Einstein_Head.jpg",
                        "is_correct": true
                    },
                    {
                        "id": "p2",
                        "name": "William Shakespeare",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a2/Shakespeare.jpg/400px-Shakespeare.jpg",
                        "is_correct": false
                    },
                    {
                        "id": "p3",
                        "name": "Marie Curie",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c8/Marie_Curie_c._1920s.jpg/400px-Marie_Curie_c._1920s.jpg",
                        "is_correct": true
                    },
                    {
                        "id": "p4",
                        "name": "Leonardo da Vinci",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/Francesco_Melzi_-_Portrait_of_Leonardo.png/400px-Francesco_Melzi_-_Portrait_of_Leonardo.png",
                        "is_correct": false
                    }
                ]
            }'::jsonb
        );

        -- CLUE 3: Faculty Member / Organizer Witness PIN
        INSERT INTO public.clues (
            id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            c3, 3, 'CASE FILE #03', 'The Silent Witness',
            'An eyewitness saw the killer fleeing the Grand Library with a stained velvet glove. They refuse to speak over radio — find our live Witness on campus and obtain their 4-digit Clearance PIN.',
            'Witness Testimony: "I saw Dr. Julian Vance rushing out of the Grand Library holding a Poisoned Chalice! He dropped a brass token engraved with part of the vault code: CRIMSON."',
            'Faculty Lounge / Society Desk (Check with Witness)',
            'Ask the designated Faculty Member or Society Organizer wearing the Red Lanyard for today''s Witness PIN.',
            TRUE,
            'Upload a team selfie WITH the Faculty Member / Organizer Witness to confirm your interrogation!',
            700, 200, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            c3, 'pin_code', 'Witness Clearance PIN',
            'Meet the live campus witness (Faculty Member or Society Organizer) and enter the secret PIN they give you.',
            '{
                "prompt": "Enter the 4-digit Witness Clearance PIN:",
                "secret_pin": "4829",
                "hint": "Locate the society organizer or faculty witness wearing the Red Lanyard."
            }'::jsonb
        );

        -- CLUE 4: Final Cipher PIN leading to Final Accusation
        INSERT INTO public.clues (
            id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            c4, 4, 'CASE FILE #04', 'The Vault of Motives',
            'Every clue connects: the Poisoned Chalice, the Grand Library, and Dr. Julian Vance. Crack the final numeric lock found at the Library entrance to retrieve the last digit of the master code.',
            'Vault Opened! Inside lies Lord Blackwood''s will — Dr. Julian Vance was about to be cut out of the estate. The final piece of the master seal is "-7", making the full code: CRIMSON-7. Head to Final Accusation!',
            'Library Entrance — Reading Hall Archway',
            '',
            FALSE,
            'No photo required for the final vault — proceed directly to the Final Accusation!',
            800, 250, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            c4, 'pin_code', 'The Blackwood Vault Lock',
            'Count the letters in the victim''s surname (BLACKWOOD) and append the number of clues in this case (4) to form the vault code, or find the physical tag at the Library.',
            '{
                "prompt": "Enter the Vault Lock Code:",
                "secret_pin": "94",
                "hint": "BLACKWOOD has 9 letters + 4 case files."
            }'::jsonb
        );
    END IF;
END $$;
