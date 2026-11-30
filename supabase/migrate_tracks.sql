-- ============================================================================
-- MIGRATION: MULTI-TRACK INVESTIGATION WORKFLOWS (BRANCHING CLUE TRAILS)
-- ============================================================================
-- Run this in your Supabase Dashboard -> SQL Editor -> New Query.
-- Safe to run on your existing live database: preserves existing teams & clues!
-- ============================================================================

-- 1. Create tracks table
CREATE TABLE IF NOT EXISTS public.tracks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    color TEXT NOT NULL DEFAULT '#C81D25',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Add track_id to users and clues
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS track_id UUID REFERENCES public.tracks(id) ON DELETE SET NULL;
ALTER TABLE public.clues ADD COLUMN IF NOT EXISTS track_id UUID REFERENCES public.tracks(id) ON DELETE CASCADE;

-- 3. Replace global UNIQUE(order_index) with per-track UNIQUE(track_id, order_index)
ALTER TABLE public.clues DROP CONSTRAINT IF EXISTS clues_order_index_key;
CREATE UNIQUE INDEX IF NOT EXISTS idx_clues_track_order ON public.clues (track_id, order_index);

-- 4. Grant service_role full privileges on tracks and all public tables
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO service_role;

-- 5. Seed Track A (for existing clues) and Track B (Shadow Trail — different locations, same Final Ending)
DO $$
DECLARE
    track_a UUID;
    track_b UUID;
    b1 UUID := gen_random_uuid();
    b2 UUID := gen_random_uuid();
    b3 UUID := gen_random_uuid();
    b4 UUID := gen_random_uuid();
BEGIN
    -- Create or fetch Track A
    SELECT id INTO track_a FROM public.tracks WHERE name = 'Track A — Crimson Trail' LIMIT 1;
    IF track_a IS NULL THEN
        INSERT INTO public.tracks (name, description, color, is_active)
        VALUES ('Track A — Crimson Trail', 'Courtyard -> Science Wing -> Faculty Lounge -> Library Archway', '#C81D25', TRUE)
        RETURNING id INTO track_a;
    END IF;

    -- Assign any existing clues & teams without a track to Track A
    UPDATE public.clues SET track_id = track_a WHERE track_id IS NULL;
    UPDATE public.users SET track_id = track_a WHERE role = 'team' AND track_id IS NULL;

    -- Create Track B if it doesn't exist yet
    SELECT id INTO track_b FROM public.tracks WHERE name = 'Track B — Shadow Trail' LIMIT 1;
    IF track_b IS NULL THEN
        INSERT INTO public.tracks (name, description, color, is_active)
        VALUES ('Track B — Shadow Trail', 'Auditorium -> Cafeteria Patio -> Admin Block Witness -> Clock Tower', '#D4A359', TRUE)
        RETURNING id INTO track_b;

        -- Track B Clue 1: General Knowledge Trivia
        INSERT INTO public.clues (
            id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            b1, track_b, 1, 'SHADOW FILE #01', 'The Backstage Note',
            'Before collapsing at the gala, Lord Blackwood met someone secretly behind the Main Auditorium stage. Pass the campus trivia check to unlock the backstage security log.',
            'Security log shows a doctor carrying a silver chalice heading toward the Grand Library. A torn ticket stub points to the Main Auditorium entrance — find the gold envelope marked #B1.',
            'Main Auditorium — Front Entrance Pillars',
            '',
            TRUE,
            'Upload a team selfie holding the Gold Envelope #B1 at the Main Auditorium entrance.',
            500, 150, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            b1, 'trivia', 'Campus General Knowledge Check',
            'Answer at least 2 out of 3 general knowledge questions correctly to unlock the security log.',
            '{
                "pass_score": 2,
                "questions": [
                    {
                        "id": "bq1",
                        "question": "Which country is home to the Great Wall?",
                        "options": ["Japan", "China", "Thailand", "South Korea"],
                        "correct_index": 1
                    },
                    {
                        "id": "bq2",
                        "question": "How many continents are there on Earth?",
                        "options": ["5", "6", "7", "8"],
                        "correct_index": 2
                    },
                    {
                        "id": "bq3",
                        "question": "Which gas do plants absorb from the atmosphere during photosynthesis?",
                        "options": ["Carbon Dioxide", "Oxygen", "Nitrogen", "Helium"],
                        "correct_index": 0
                    }
                ]
            }'::jsonb
        );

        -- Track B Clue 2: Famous Personality Photo Match
        INSERT INTO public.clues (
            id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            b2, track_b, 2, 'SHADOW FILE #02', 'The Cafeteria Cipher',
            'A waiter overheard the suspect discussing famous artists and performers at the Cafeteria Patio. Identify the correct faces to unlock the waiter''s statement.',
            'The waiter remembers the suspect''s surname: "Vance" — a physician who had a heated argument with Lord Blackwood! Head to the Cafeteria Patio noticeboard and find the gold ribbon.',
            'Cafeteria Patio — Outdoor Seating Noticeboard',
            '',
            TRUE,
            'Upload a team selfie next to the Gold Ribbon marker at the Cafeteria Patio.',
            600, 150, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            b2, 'photo_match', 'Iconic Arts & Cinema Lineup',
            'Select BOTH famous figures from Cinema & Music (Charlie Chaplin & Wolfgang Mozart) below.',
            '{
                "prompt": "Select the 2 icons of Cinema & Music from the portraits below:",
                "items": [
                    {
                        "id": "bp1",
                        "name": "Charlie Chaplin",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg",
                        "is_correct": true
                    },
                    {
                        "id": "bp2",
                        "name": "Albert Einstein",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg",
                        "is_correct": false
                    },
                    {
                        "id": "bp3",
                        "name": "Wolfgang Mozart",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg",
                        "is_correct": true
                    },
                    {
                        "id": "bp4",
                        "name": "Nikola Tesla",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg",
                        "is_correct": false
                    }
                ]
            }'::jsonb
        );

        -- Track B Clue 3: Faculty / Organizer Witness PIN
        INSERT INTO public.clues (
            id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            b3, track_b, 3, 'SHADOW FILE #03', 'The Admin Block Informant',
            'An informant near the Admin Block saw Dr. Julian Vance hiding something after the gala. Meet Witness #2 on campus to get their 4-digit Clearance PIN.',
            'Informant Testimony: "Dr. Julian Vance used a Poisoned Chalice inside the Grand Library! He dropped a tag stamped with the first half of the master code: CRIMSON."',
            'Admin Block — Ground Floor Corridor',
            'Find the Faculty Member or Organizer wearing the Gold/Yellow Lanyard for Witness #2''s PIN.',
            TRUE,
            'Upload a team selfie WITH Witness #2 (Admin Block Organizer/Faculty)!',
            700, 200, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            b3, 'pin_code', 'Informant Clearance PIN',
            'Meet Witness #2 near the Admin Block and enter the 4-digit PIN they give you.',
            '{
                "prompt": "Enter Witness #2 Clearance PIN:",
                "secret_pin": "7315",
                "hint": "Look for the society organizer or faculty witness wearing the Gold/Yellow Lanyard."
            }'::jsonb
        );

        -- Track B Clue 4: Final Convergence Lock -> Same Final Accusation!
        INSERT INTO public.clues (
            id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
            location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
            base_points, min_points, decay_per_min
        ) VALUES (
            b4, track_b, 4, 'SHADOW FILE #04', 'The Clock Tower Seal',
            'All trails converge! Unlock the final locker tag near the Clock Tower to recover the last digit of the Master Seal Code.',
            'Seal Broken! The final piece of the master code is "-7" (full code: CRIMSON-7). You have all the proof: Dr. Julian Vance, Poisoned Chalice, Grand Library. Submit your Final Accusation!',
            'Clock Tower — Central Lawn Bench',
            '',
            FALSE,
            'No photo needed — proceed directly to the Final Accusation!',
            800, 250, 5
        );

        INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
            b4, 'pin_code', 'Clock Tower Cipher',
            'Count the letters in the word SHADOW (6) and append the number of clues in your trail (4).',
            '{
                "prompt": "Enter the Clock Tower Code:",
                "secret_pin": "64",
                "hint": "SHADOW (6 letters) + 4 clues = 64."
            }'::jsonb
        );
    END IF;
END $$;
