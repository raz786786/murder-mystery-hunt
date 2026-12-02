-- ============================================================================
-- SCAVENGER HUNT 2026 — COMPLETE SUPABASE SETUP & STORY SEED
-- ============================================================================
-- Run this ENTIRE script in Supabase Dashboard -> SQL Editor -> New Query.
-- 1. Ensures tracks, game_unlocked, RLS, and service_role permissions exist.
-- 2. Loads "Scavenger Hunt 2026" (Team A Route + Team B Route, 5 clues each).
-- 3. Starts with cases CLOSED (is_active = FALSE) until Admin unlocks at 11:30 AM!
-- ============================================================================

-- A. Ensure required columns & tables exist
CREATE TABLE IF NOT EXISTS public.tracks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    color TEXT NOT NULL DEFAULT '#C81D25',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.users ADD COLUMN IF NOT EXISTS track_id UUID REFERENCES public.tracks(id) ON DELETE SET NULL;
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS game_unlocked BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE public.clues ADD COLUMN IF NOT EXISTS track_id UUID REFERENCES public.tracks(id) ON DELETE CASCADE;

ALTER TABLE public.clues DROP CONSTRAINT IF EXISTS clues_order_index_key;
CREATE UNIQUE INDEX IF NOT EXISTS idx_clues_track_order ON public.clues (track_id, order_index);

-- B. Update Event Settings (Cases CLOSED until Admin unlocks!)
UPDATE public.event_settings
SET
    event_title = 'Scavenger Hunt 2026 — CRIMSON-7',
    event_subtitle = 'Chairman was last seen in the Main Lobby with a poisoned cup because he knew about hidden file CRIMSON-7. Follow your 5-clue route to CPED Backside.',
    is_active = FALSE,
    final_suspect = 'Chairman',
    final_weapon = 'Poisoned Cup',
    final_location = 'Main Lobby',
    final_secret_code = 'CRIMSON-7',
    final_bonus_points = 1000,
    updated_at = NOW()
WHERE id = 1;

-- C. Reset old demo clues/tracks and seed Team A Route + Team B Route
DELETE FROM public.photo_submissions;
DELETE FROM public.team_progress;
DELETE FROM public.final_accusations;
DELETE FROM public.minigames;
DELETE FROM public.clues;
DELETE FROM public.tracks;

UPDATE public.users SET track_id = NULL, game_unlocked = FALSE, total_points = 0, is_eliminated = FALSE WHERE role = 'team';

DO $$
DECLARE
    track_a UUID := gen_random_uuid();
    track_b UUID := gen_random_uuid();
    a1 UUID := gen_random_uuid();
    a2 UUID := gen_random_uuid();
    a3 UUID := gen_random_uuid();
    a4 UUID := gen_random_uuid();
    a5 UUID := gen_random_uuid();
    b1 UUID := gen_random_uuid();
    b2 UUID := gen_random_uuid();
    b3 UUID := gen_random_uuid();
    b4 UUID := gen_random_uuid();
    b5 UUID := gen_random_uuid();
BEGIN
    -- Create Team A & Team B Routes
    INSERT INTO public.tracks (id, name, description, color, is_active) VALUES
        (track_a, 'Team A Route', 'Main Lobby -> DS Lab -> Networking Lab -> Faculty Notice Board -> Admin Office -> CPED Backside', '#C81D25', TRUE),
        (track_b, 'Team B Route', 'Main Lobby -> Classroom 1 -> Classroom 2 -> ES Lab -> Upstairs Corridor -> CPED Backside', '#D4A359', TRUE);

    -- ========================================================================
    -- TEAM A ROUTE (5 CLUES -> CPED BACKSIDE FINAL ACCUSATION)
    -- ========================================================================

    -- Clue A1: Main Lobby (Caesar +3 Cipher + General Questions)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        a1, track_a, 1, 'CLUE A1', 'Main Lobby — The Ciphered Collapse',
        'Chairman was last seen here in the Main Lobby holding a poisoned cup. Before he collapsed, he wrote a Caesar (+3) ciphered message: "WKH ILOH LV LQ WKH OFE." Decode it and answer the questions below to find where CRIMSON-7 was first accessed.',
        'Decoded: "THE FILE IS IN THE LAB." Chairman knew about CRIMSON-7, and the hidden file was first accessed in DS Lab! Proceed to DS Lab.',
        'Main Lobby -> Next: DS Lab',
        'Check with the Main Lobby volunteer for your Route A envelope.',
        TRUE,
        'Upload a team selfie in the Main Lobby holding your Route A Clue #1 envelope/prop.',
        500, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        a1, 'trivia', 'Main Lobby Cipher & Intel Check',
        'Decode the Caesar +3 cipher ("WKH ILOH LV LQ WKH OFE.") and answer all 3 questions.',
        '{
            "pass_score": 3,
            "questions": [
                {
                    "id": "a1q1",
                    "question": "Where was Chairman last seen?",
                    "options": ["Admin Office", "Main Lobby", "CPED Backside", "ES Lab"],
                    "correct_index": 1
                },
                {
                    "id": "a1q2",
                    "question": "What was Chairman holding in his hand?",
                    "options": ["A silver dagger", "A locked briefcase", "A poisoned cup", "A keycard"],
                    "correct_index": 2
                },
                {
                    "id": "a1q3",
                    "question": "What does the Caesar (+3) cipher \"WKH ILOH LV LQ WKH OFE.\" decode to?",
                    "options": ["THE FILE IS IN THE LAB.", "THE CUP IS IN THE LOBBY.", "THE WITNESS IS AT CPED.", "THE KEY IS IN ADMIN."],
                    "correct_index": 0
                }
            ]
        }'::jsonb
    );

    -- Clue A2: DS Lab (Incomplete Password CRIMSON-7ADMIN)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        a2, track_a, 2, 'CLUE A2', 'DS Lab — The Incomplete Password',
        'A computer in DS Lab shows an incomplete password: CRIMSON-7_____. Five hidden letters are placed on 5 desks in this lab. Find all 5 letters and enter the completed password below!',
        'Password accepted! CRIMSON-7ADMIN reveals the hidden file was moved toward the Admin Office — trace its network trail next in the Networking Lab!',
        'DS Lab -> Next: Networking Lab',
        'Search 5 desks in DS Lab for the hidden letters (A, D, M, I, N).',
        TRUE,
        'Upload a team selfie in DS Lab with the sticky note / computer clue.',
        550, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        a2, 'pin_code', 'DS Lab Terminal Password',
        'Find the 5 hidden letters on desks in DS Lab to complete CRIMSON-7_____.',
        '{
            "prompt": "Enter the Completed Password:",
            "secret_pin": "CRIMSON-7ADMIN",
            "hint": "Combine CRIMSON-7 with the 5 letters hidden on the desks."
        }'::jsonb
    );

    -- Clue A3: Networking Lab (Scrambled Message -> NOTICE BOARD)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        a3, track_a, 3, 'CLUE A3', 'Networking Lab — Scrambled Transmission',
        'On the wall of Networking Lab is a scrambled message: "CIONTEB OARDR". Unscramble the letters to reveal the next campus location!',
        'Unscrambled: NOTICE BOARD! Faculty controls the official notices — head to the Faculty Notice Board immediately for the printed log entry.',
        'Networking Lab -> Next: Faculty Notice Board',
        'Look for the scrambled letters posted on the Networking Lab wall.',
        TRUE,
        'Upload a team selfie with the scrambled message in Networking Lab.',
        600, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        a3, 'pin_code', 'Unscramble the Wall Message',
        'Rearrange the letters of "CIONTEB OARDR" to reveal a 2-word campus place.',
        '{
            "prompt": "Enter the Unscrambled Location:",
            "secret_pin": "NOTICE BOARD",
            "hint": "Two words — where faculty post official announcements."
        }'::jsonb
    );

    -- Clue A4: Faculty Notice Board (Log Entry Acrostic -> ADMIN)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        a4, track_a, 4, 'CLUE A4', 'Faculty Notice Board — The Printed Log',
        'Read the printed log entry at the Faculty Notice Board: "Admin office was opened at 10:45 PM. / Chairman entered alone. / He carried a folder. / No one else was allowed inside. / The folder was labeled CRIMSON-7." Decode the hidden word pointing to the next office!',
        'Log decoded: ADMIN! The witness PIN is waiting at the Admin Office. Head to the Admin Office right now.',
        'Faculty Notice Board -> Next: Admin Office',
        'Check the printed log pinned to the Faculty Notice Board.',
        TRUE,
        'Upload a team selfie standing in front of the Faculty Notice Board log.',
        650, 200, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        a4, 'pin_code', 'Notice Board Log Decoder',
        'Enter the 5-letter office word revealed by the log entry.',
        '{
            "prompt": "Enter the Decoded Office Word:",
            "secret_pin": "ADMIN",
            "hint": "Which office was opened at 10:45 PM?"
        }'::jsonb
    );

    -- Clue A5: Admin Office (Faculty Witness PIN 4829 -> CPED Backside!)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        a5, track_a, 5, 'CLUE A5', 'Admin Office — The 4-Digit Date Code',
        'A note at the Admin Office reads: "4829 is not a vault code. It is a date — the fourth month, the eighth day, the twenty-ninth minute." Meet the volunteer / witness at Admin Office and enter the 4-digit Clearance PIN.',
        'Hidden Diary Entry Unlocked: "April 8, 11:29 PM — Chairman staged his own poisoning. The cup was never poisoned. He wanted to expose CRIMSON-7. The real murderer is the person who gave you this clue." Race to CPED Backside and submit your Final Accusation!',
        'Admin Office -> FINAL DESTINATION: CPED Backside',
        'Obtain the 4-digit Witness PIN at Admin Office, then rush to CPED Backside!',
        FALSE,
        'No photo required — race to CPED Backside and open Final Accusation!',
        750, 250, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        a5, 'pin_code', 'Admin Office Witness PIN',
        'Enter the 4-digit Witness Clearance PIN from Admin Office.',
        '{
            "prompt": "Enter the 4-Digit Witness PIN:",
            "secret_pin": "4829",
            "hint": "Fourth month (4), eighth day (8), twenty-ninth minute (29)."
        }'::jsonb
    );

    -- ========================================================================
    -- TEAM B ROUTE (5 CLUES -> CPED BACKSIDE FINAL ACCUSATION)
    -- ========================================================================

    -- Clue B1: Main Lobby (Riddle -> POISONED CUP)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        b1, track_b, 1, 'CLUE B1', 'Main Lobby — The Fatal Riddle',
        'A riddle card sits beside the cup in the Main Lobby: "I am carried by hands. I am filled with poison. I am placed near Chairman. What am I?" Solve the riddle and questions to uncover your first destination.',
        'Correct: Poisoned Cup! Forensic residue on the cup points straight to Classroom 1. Head to Classroom 1 now.',
        'Main Lobby -> Next: Classroom 1',
        'Check with the Main Lobby volunteer for your Route B riddle card.',
        TRUE,
        'Upload a team selfie in the Main Lobby with the Route B riddle card / cup prop.',
        500, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        b1, 'trivia', 'Main Lobby Riddle Check',
        'Solve the riddle and verify the Main Lobby crime scene details.',
        '{
            "pass_score": 3,
            "questions": [
                {
                    "id": "b1q1",
                    "question": "\"I am carried by hands. I am filled with poison. I am placed near Chairman.\" What am I?",
                    "options": ["Poisoned Cup", "Hidden Folder", "Vault Box", "Mirror"],
                    "correct_index": 0
                },
                {
                    "id": "b1q2",
                    "question": "Where was Chairman last seen?",
                    "options": ["Classroom 1", "Main Lobby", "Upstairs Corridor", "ES Lab"],
                    "correct_index": 1
                },
                {
                    "id": "b1q3",
                    "question": "What is the name of the hidden departmental file Chairman knew about?",
                    "options": ["SHADOW-9", "ADMIN-4", "CRIMSON-7", "VAULT-94"],
                    "correct_index": 2
                }
            ]
        }'::jsonb
    );

    -- Clue B2: Classroom 1 (Crossword -> ES LAB)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        b2, track_b, 2, 'CLUE B2', 'Classroom 1 — The Evidence Crossword',
        'Solve the crossword puzzle in Classroom 1 (words: POISON, CUP, CHAIRMAN, CRIMSON, LOBBY, WITNESS, LIE, FILE). The highlighted letters reveal a lab name — enter it below!',
        'Crossword solved: ES LAB! But first, a locked vault box awaits in Classroom 2 before you can enter ES Lab. Move to Classroom 2!',
        'Classroom 1 -> Next: Classroom 2',
        'Collect the crossword sheet from the Classroom 1 volunteer.',
        TRUE,
        'Upload a team selfie in Classroom 1 holding your completed crossword sheet.',
        550, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        b2, 'pin_code', 'Classroom 1 Crossword Secret',
        'Enter the hidden 2-word lab location revealed by the highlighted crossword letters.',
        '{
            "prompt": "Enter the Hidden Lab Name:",
            "secret_pin": "ES LAB",
            "hint": "Two words — a 2-letter abbreviation followed by LAB."
        }'::jsonb
    );

    -- Clue B3: Classroom 2 (Vault Lock Box PIN = 94)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        b3, track_b, 3, 'CLUE B3', 'Classroom 2 — The Vault Lock Box',
        'The vault lock box in Classroom 2 needs a 2-digit PIN: "Take the number of letters in MURDER plus 3. Then take the number of letters in LIE plus 1." Crack the PIN to open the vault!',
        'Vault Lock Opened (PIN 94)! Inside is a clearance slip leading to the ES Lab log entry. Head to ES Lab now!',
        'Classroom 2 -> Next: ES Lab',
        'Find the Vault Lock Box prop in Classroom 2.',
        TRUE,
        'Upload a team selfie in Classroom 2 with the Vault Lock Box.',
        600, 150, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        b3, 'pin_code', 'Vault Lock Box PIN',
        'Calculate the 2-digit Vault PIN from the riddle.',
        '{
            "prompt": "Enter the 2-Digit Vault PIN:",
            "secret_pin": "94",
            "hint": "MURDER (6 letters) + 3 = 9; LIE (3 letters) + 1 = 4."
        }'::jsonb
    );

    -- Clue B4: ES Lab (Log Entry Acrostic -> UPSTAIRS)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        b4, track_b, 4, 'CLUE B4', 'ES Lab — The 11:00 PM Log',
        'Read the ES Lab log entry: "Upstairs corridor was used at 11:00 PM. / Someone placed a folder there. / The folder was marked CRIMSON-7. / No one saw the person. / The person left before 11:15 PM." Enter the 1-word location clue!',
        'Log decoded: UPSTAIRS! A mirror and reversed cipher are waiting in the Upstairs Corridor. Head upstairs now!',
        'ES Lab -> Next: Upstairs Corridor',
        'Check the printed log entry at the ES Lab checkpoint.',
        TRUE,
        'Upload a team selfie in ES Lab with the 11:00 PM log entry.',
        650, 200, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        b4, 'pin_code', 'ES Lab Log Decoder',
        'Enter the 1-word location revealed by the ES Lab log entry.',
        '{
            "prompt": "Enter the Next Location Word:",
            "secret_pin": "UPSTAIRS",
            "hint": "Which corridor was used at 11:00 PM?"
        }'::jsonb
    );

    -- Clue B5: Upstairs Corridor (Mirror Reversed Text -> CPED Backside!)
    INSERT INTO public.clues (
        id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text,
        location_hint, faculty_contact_hint, requires_photo_proof, photo_prompt,
        base_points, min_points, decay_per_min
    ) VALUES (
        b5, track_b, 5, 'CLUE B5', 'Upstairs Corridor — The Mirror Cipher',
        'Hold the reversed text up to the mirror in the Upstairs Corridor: "ЯAƎИ IƧ ƎИO ƆIԳAЯƆ ƎHT". Uncover who holds the real key and where they are waiting!',
        'Mirror Decoded: "THE REAL KEY IS WITH THE FACULTY WITNESS." Race to CPED Backside right now and submit your Final Accusation!',
        'Upstairs Corridor -> FINAL DESTINATION: CPED Backside',
        'Use the mirror prop in the Upstairs Corridor, then rush to CPED Backside!',
        FALSE,
        'No photo required — race to CPED Backside and open Final Accusation!',
        750, 250, 4
    );

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES (
        b5, 'trivia', 'Mirror Message Verification',
        'Confirm who holds the real key and where to meet them.',
        '{
            "pass_score": 2,
            "questions": [
                {
                    "id": "b5q1",
                    "question": "According to the hidden mirror message, who holds the real key?",
                    "options": ["Lab Assistant", "Faculty Witness", "Security Guard", "Student Volunteer"],
                    "correct_index": 1
                },
                {
                    "id": "b5q2",
                    "question": "Where is the Faculty Witness waiting for the Final Accusation?",
                    "options": ["CPED Backside", "Main Lobby", "DS Lab", "Classroom 2"],
                    "correct_index": 0
                }
            ]
        }'::jsonb
    );
END $$;

-- D. Ensure RLS & service_role permissions are clean
ALTER TABLE IF EXISTS public.event_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.tracks ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.clues ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.minigames ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.team_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.photo_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.final_accusations ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
