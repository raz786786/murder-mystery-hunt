-- ============================================================================
-- THE LAST SIP OF CRIMSON-7 — COMPLETE 5-ROUTE, 25-CLUE SUPABASE SEED
-- ============================================================================
-- Run this ENTIRE script in Supabase Dashboard -> SQL Editor -> New Query.
-- 1. Adds hint_1, hint_2, and evidence_fragment columns to clues.
-- 2. Seeds all 5 Routes (Red, Blue, Green, Gold, Black) with 25 clues.
-- 3. Uses "Professor" everywhere (never "Chairman"), keeps all answers server-side.
-- 4. Starts with cases CLOSED (is_active = FALSE) until Admin unlocks!
-- ============================================================================

-- A. Ensure required tables & columns exist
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
ALTER TABLE public.clues ADD COLUMN IF NOT EXISTS hint_1 TEXT DEFAULT '';
ALTER TABLE public.clues ADD COLUMN IF NOT EXISTS hint_2 TEXT DEFAULT '';
ALTER TABLE public.clues ADD COLUMN IF NOT EXISTS evidence_fragment TEXT DEFAULT '';
ALTER TABLE public.event_settings ADD COLUMN IF NOT EXISTS gate_penalty_seconds INTEGER NOT NULL DEFAULT 5;
ALTER TABLE public.team_progress ADD COLUMN IF NOT EXISTS gate_passed_at TIMESTAMPTZ;
ALTER TABLE public.team_progress ADD COLUMN IF NOT EXISTS gate_locked_until TIMESTAMPTZ;

ALTER TABLE public.clues DROP CONSTRAINT IF EXISTS clues_order_index_key;
CREATE UNIQUE INDEX IF NOT EXISTS idx_clues_track_order ON public.clues (track_id, order_index);

-- B. Update Event Settings (Cases CLOSED until Admin unlocks)
UPDATE public.event_settings
SET
    event_title = 'THE LAST SIP OF CRIMSON-7',
    event_subtitle = 'Late last night at 11:00 PM, the Professor collapsed in the Main Lobby holding a RED cup. At 10:45 PM, he entered the Admin Office alone with folder CRIMSON-7. The Faculty Witness will testify at 3:00 PM at CPED Backside. Solve your clues, collect evidence, and name the real killer.',
    is_active = FALSE,
    final_suspect = 'Officer',
    final_weapon = 'Poisoned tea in a thermos',
    final_location = 'CPED Backside',
    final_secret_code = 'CRIMSON-7',
    final_bonus_points = 500,
    gate_penalty_seconds = 5,
    updated_at = NOW()
WHERE id = 1;

-- C. Reset old clues/tracks and seed 5 Routes (25 Clues)
DELETE FROM public.photo_submissions;
DELETE FROM public.team_progress;
DELETE FROM public.final_accusations;
DELETE FROM public.minigames;
DELETE FROM public.clues;
DELETE FROM public.tracks;

UPDATE public.users SET track_id = NULL, game_unlocked = FALSE, total_points = 0, is_eliminated = FALSE WHERE role = 'team';

DO $$
DECLARE
    t_red UUID := gen_random_uuid();
    t_blue UUID := gen_random_uuid();
    t_green UUID := gen_random_uuid();
    t_gold UUID := gen_random_uuid();
    t_black UUID := gen_random_uuid();

    r1 UUID := gen_random_uuid(); r2 UUID := gen_random_uuid(); r3 UUID := gen_random_uuid(); r4 UUID := gen_random_uuid(); r5 UUID := gen_random_uuid();
    b1 UUID := gen_random_uuid(); b2 UUID := gen_random_uuid(); b3 UUID := gen_random_uuid(); b4 UUID := gen_random_uuid(); b5 UUID := gen_random_uuid();
    g1 UUID := gen_random_uuid(); g2 UUID := gen_random_uuid(); g3 UUID := gen_random_uuid(); g4 UUID := gen_random_uuid(); g5 UUID := gen_random_uuid();
    y1 UUID := gen_random_uuid(); y2 UUID := gen_random_uuid(); y3 UUID := gen_random_uuid(); y4 UUID := gen_random_uuid(); y5 UUID := gen_random_uuid();
    k1 UUID := gen_random_uuid(); k2 UUID := gen_random_uuid(); k3 UUID := gen_random_uuid(); k4 UUID := gen_random_uuid(); k5 UUID := gen_random_uuid();
BEGIN
    INSERT INTO public.tracks (id, name, description, color, is_active) VALUES
        (t_red,   'Team Red — Red Cup Trail',     'Main Lobby -> DS Lab -> Classroom 1 -> Faculty Notice Board -> Upstairs Corridor -> CPED Backside', '#C81D25', TRUE),
        (t_blue,  'Team Blue — Blue File Trail',   'Classroom 2 -> Networking Lab -> Main Lobby -> ES Lab -> Admin Office -> CPED Backside', '#3B82F6', TRUE),
        (t_green, 'Team Green — Green Ink Trail',  'ES Lab -> Upstairs Corridor -> Admin Office -> Classroom 1 -> DS Lab -> CPED Backside', '#10B981', TRUE),
        (t_gold,  'Team Gold — Gold Key Trail',    'Faculty Notice Board -> Admin Office -> DS Lab -> Classroom 2 -> Networking Lab -> CPED Backside', '#D4A359', TRUE),
        (t_black, 'Team Black — Black Clock Trail','Upstairs Corridor -> Main Lobby -> Networking Lab -> Faculty Notice Board -> Classroom 2 -> CPED Backside', '#94A3B8', TRUE);

    -- ========================================================================
    -- ROUTE 1: TEAM RED (RED CUP TRAIL)
    -- ========================================================================
    INSERT INTO public.clues (id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text, location_hint, hint_1, hint_2, evidence_fragment, requires_photo_proof, photo_prompt, base_points, min_points, decay_per_min) VALUES
    (r1, t_red, 1, 'CLUE R1', 'Main Lobby — Cipher (Caesar +3)',
     'Officer''s message: "The Professor scribbled a secret note before he fell. Each letter was pushed 3 steps forward in the alphabet. Push each letter 3 steps BACK to read it." Note: JR WR GV ODE',
     'Decoded: GO TO DS LAB! Head to DS Lab right away.', 'Main Lobby -> Next: DS Lab',
     'A becomes... shift back: D->A, E->B. Start with the first word: JR.',
     'The first word decodes to GO. The note tells you to go to a lab with the letters D and S.',
     '', TRUE, 'Stand where the Professor collapsed and point at the floor like a dramatic detective.', 500, 150, 5),
    (r2, t_red, 2, 'CLUE R2', 'DS Lab — Scrambled Words',
     'Officer''s message: "A hacker scrambled the next stop. Unscramble it, then add the number 1." Scramble: SCOOLRSAM + 1',
     'Unscrambled: CLASSROOM 1! Move to Classroom 1.', 'DS Lab -> Next: Classroom 1',
     'It is a place where students sit and teachers teach.',
     'The word starts with C and ends with M. Classroom + number 1.',
     '', TRUE, 'Strike your best "hacker at work" pose at a computer. Hoodies up if you have them!', 550, 150, 5),
    (r3, t_red, 3, 'CLUE R3', 'Classroom 1 — Mini Crossword (Acrostic)',
     'Officer''s message: "Fill the answers. The FIRST letters from top to bottom reveal the next stop (then add Board and put Faculty in front): 1) Opposite of day (N____) 2) Person leading this investigation (O______) 3) Opposite of lie (T____) 4) Writers fill pens with it (I__) 5) First word of file code name (C______) 6) Detectives collect this (E_______)."',
     'First letters spell NOTICE -> FACULTY NOTICE BOARD! Proceed there.', 'Classroom 1 -> Next: Faculty Notice Board',
     'Answers: NIGHT, OFFICER, TRUTH, INK, CRIMSON, EVIDENCE.',
     'First letters spell NOTICE. Add "Board" and put "Faculty" in front.',
     '', TRUE, 'Hold up any object as "evidence" and inspect it with a pretend magnifying glass.', 600, 150, 5),
    (r4, t_red, 4, 'CLUE R4', 'Faculty Notice Board — Acrostic Log Entry',
     'Officer''s message: "Read this log. Take the FIRST letter of every entry (then add Corridor)." 1) Unlocked at 10:45 PM, Admin Office swallowed a folder. / 2) Pens were found near the desk. / 3) Someone had entered before the Professor. / 4) The cup was already waiting in the Lobby. / 5) An anonymous message arrived at midnight. / 6) Ink stains were found on the folder. / 7) Rumours say the Witness saw everything. / 8) Silence followed the collapse.',
     'First letters spell UPSTAIRS! Head to the Upstairs Corridor.', 'Faculty Notice Board -> Next: Upstairs Corridor',
     'Look only at the first letters going down.',
     'They spell UPSTAIRS. Which corridor is upstairs?',
     '', TRUE, 'Read the notice board with the most shocked "detective gasp" face you can make.', 650, 200, 5),
    (r5, t_red, 5, 'CLUE R5', 'Upstairs Corridor — Mirror Message',
     'Officer''s message: "The final message is written backwards. Hold it to a mirror or read from the end." EDISKCAB DEPC OT OG .RETAW YLNO DLEH PUC EHT',
     'Decoded: THE CUP HELD ONLY WATER. GO TO CPED BACKSIDE! Your Evidence Fragment: WATER.', 'Upstairs Corridor -> FINAL: CPED Backside',
     'Start reading from the last letter.',
     'The message ends with: ...GO TO CPED BACKSIDE. Also remember the evidence word: WATER.',
     'WATER — The ''poisoned'' cup held only coloured water. The Professor''s collapse was staged.', TRUE, 'Freeze like suspects in a police line-up. Hold a number card or paper with your team number.', 750, 250, 5);

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES
    (r1, 'pin_code', 'Decode Next Location', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"DS Lab","accepted_pins":["DS Lab","Go to DS Lab","Go DS Lab","DSLab","Data Science Lab","Go to Data Science Lab"],"hint":"Shift each letter 3 steps back in the alphabet."}'::jsonb),
    (r2, 'pin_code', 'Unscramble Location', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Classroom 1","accepted_pins":["Classroom 1","Classroom1","Classroom One","Class Room 1","Class 1","CR 1","CR1"],"hint":"Unscramble the room name and add 1."}'::jsonb),
    (r3, 'pin_code', 'Acrostic Location', 'Type the full next campus location.', '{"prompt":"Next Location:","secret_pin":"Faculty Notice Board","accepted_pins":["Faculty Notice Board","Faculty Noticeboard","Notice Board","Noticeboard","Faculty Board","NOTICE"],"hint":"Solve the 6 words and read their first letters top to bottom."}'::jsonb),
    (r4, 'pin_code', 'Log Acrostic Location', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Upstairs Corridor","accepted_pins":["Upstairs Corridor","Upstairs","Upstair Corridor","Upstair","Upstairs Hall","Upstairs Hallway"],"hint":"Take the first letter of each log entry, then add Corridor."}'::jsonb),
    (r5, 'pin_code', 'Mirror Destination', 'Type the final campus destination.', '{"prompt":"Final Destination:","secret_pin":"CPED Backside","accepted_pins":["CPED Backside","Go to CPED Backside","Backside of CPED","CPED Back","Back of CPED","CPEDBackside","CPED","THE CUP HELD ONLY WATER. GO TO CPED BACKSIDE","THE CUP HELD ONLY WATER GO TO CPED BACKSIDE"],"hint":"Read the message from right to left."}'::jsonb);

    -- ========================================================================
    -- ROUTE 2: TEAM BLUE (BLUE FILE TRAIL)
    -- ========================================================================
    INSERT INTO public.clues (id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text, location_hint, hint_1, hint_2, evidence_fragment, requires_photo_proof, photo_prompt, base_points, min_points, decay_per_min) VALUES
    (b1, t_blue, 1, 'CLUE B1', 'Classroom 2 — Tech Riddle',
     'Officer''s message: "I have many nodes but no leaves, cables but no roots. I connect computers without being a spider. Which lab am I named after?"',
     'Correct: NETWORKING LAB! Proceed to Networking Lab.', 'Classroom 2 -> Next: Networking Lab',
     'Think: computers connected together.',
     'The word is NETWORK. Add "ing" and "Lab".',
     '', TRUE, 'Form a human network: link arms or hands in a chain and smile.', 500, 150, 5),
    (b2, t_blue, 2, 'CLUE B2', 'Networking Lab — Number Cipher (A=1..Z=26)',
     'Officer''s message: "Every number is a letter. A=1, B=2, C=3 ... Z=26." Decode: 13-1-9-14 / 12-15-2-2-25',
     'Decoded: MAIN LOBBY! Go to the Main Lobby.', 'Networking Lab -> Next: Main Lobby',
     'Write the alphabet down with numbers beside it.',
     '13=M, 1=A, 9=I, 14=N. It is the place where the Professor collapsed.',
     '', TRUE, 'Everyone makes a WiFi-signal shape with their arms. Bonus: ask another team to join!', 550, 150, 5),
    (b3, t_blue, 3, 'CLUE B3', 'Main Lobby — Case Memory Test',
     'Officer''s message: "Prove you were listening in the briefing. Q1) What colour was the cup? Take the MIDDLE letter of that colour. Q2) What is the file''s code name? Take its 5th letter. Put the two letters together, then add LAB."',
     'Correct: ES LAB! Head to ES Lab.', 'Main Lobby -> Next: ES Lab',
     'Q1 colour is RED. Q2 code name is CRIMSON.',
     'Middle of RED = E. 5th letter of CRIMSON = S.',
     '', TRUE, 'Hold up a cup (or a cup-shaped hand) and toast: "Cheers... NOT!"', 600, 150, 5),
    (b4, t_blue, 4, 'CLUE B4', 'ES Lab — Morse Code',
     'Officer''s message: "Tap, tap... A secret beeping message came through: .- -.. -- .. -. / --- ..-. ..-. .. -.-. ."',
     'Decoded: ADMIN OFFICE! Go to the Admin Office.', 'ES Lab -> Next: Admin Office',
     'Use a Morse chart (. = short, - = long, / = new word).',
     'Starts with .- = A and -.. = D.',
     '', TRUE, 'Strike a "sending an SOS" pose, one team member tapping the message on a table.', 650, 200, 5),
    (b5, t_blue, 5, 'CLUE B5', 'Admin Office — Scrambled Sentence',
     'Officer''s message: "My notes got shuffled! Put the words in the correct order: NOW BACKSIDE GO CPED TO"',
     'Decoded: GO TO CPED BACKSIDE! Your Evidence Fragment: FRIEND.', 'Admin Office -> FINAL: CPED Backside',
     'It is an instruction starting with "GO".',
     'GO TO CPED BACKSIDE. Remember the evidence word: FRIEND.',
     'FRIEND — The Professor received secret notes from ''a friend in uniform'' telling him to fake the poisoning. He was manipulated.', TRUE, 'Sneak across the room like spies carrying a secret file (any folder).', 750, 250, 5);

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES
    (b1, 'pin_code', 'Solve the Riddle', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Networking Lab","accepted_pins":["Networking Lab","Network Lab","NetworkingLab","NetworkLab","Networking","Networks Lab"],"hint":"Think about how computers connect."}'::jsonb),
    (b2, 'pin_code', 'Decode A1Z26 Cipher', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Main Lobby","accepted_pins":["Main Lobby","Lobby","MainLobby","Main Hall"],"hint":"Convert each number to its letter (A=1, B=2 ... Z=26)."}'::jsonb),
    (b3, 'pin_code', 'Memory Test Location', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"ES Lab","accepted_pins":["ES Lab","ESLab","E S Lab","Embedded Systems Lab"],"hint":"Recall the cup colour and file codename from the briefing."}'::jsonb),
    (b4, 'pin_code', 'Decode Morse Code', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Admin Office","accepted_pins":["Admin Office","Administration Office","AdminOffice","Admin","Admin Block"],"hint":"Use a standard Morse code chart (. = dot, - = dash)."}'::jsonb),
    (b5, 'pin_code', 'Unscramble Destination', 'Type the final campus destination.', '{"prompt":"Final Destination:","secret_pin":"CPED Backside","accepted_pins":["CPED Backside","Go to CPED Backside","Go to CPED Backside Now","Now Go to CPED Backside","Backside of CPED","CPED Back","CPEDBackside","CPED"],"hint":"Reorder the shuffled words into a campus destination."}'::jsonb);

    -- ========================================================================
    -- ROUTE 3: TEAM GREEN (GREEN INK TRAIL)
    -- ========================================================================
    INSERT INTO public.clues (id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text, location_hint, hint_1, hint_2, evidence_fragment, requires_photo_proof, photo_prompt, base_points, min_points, decay_per_min) VALUES
    (g1, t_green, 1, 'CLUE G1', 'ES Lab — Mirror Alphabet (Atbash)',
     'Officer''s message: "This code flips the alphabet: A=Z, B=Y, C=X..." Decode: FKHGZRIH XLIIRWLI',
     'Decoded: UPSTAIRS CORRIDOR! Head upstairs.', 'ES Lab -> Next: Upstairs Corridor',
     'Write A-Z, then Z-A underneath it.',
     'F=U, K=P, H=S. The place is up some steps.',
     '', TRUE, 'Put on your best "mad scientist" look with goggles or wild hair.', 500, 150, 5),
    (g2, t_green, 2, 'CLUE G2', 'Upstairs Corridor — Office Riddle',
     'Officer''s message: "I am an office, but I''m short for administration. The Professor went inside me alone at 10:45 PM. Which office am I?"',
     'Correct: ADMIN OFFICE! Head to the Admin Office.', 'Upstairs Corridor -> Next: Admin Office',
     'Think of the office with a short name: Ad_____.',
     'It is the office where the Professor carried his folder.',
     '', TRUE, 'Spy-sneak up the stairs in single file, one behind the other.', 550, 150, 5),
    (g3, t_green, 3, 'CLUE G3', 'Admin Office — First-Letter Sentence',
     'Officer''s message: "Silly sentence, serious message. Take the FIRST letter of every word: Cats Like Always Sleeping Soundly. Rabbits Often Open Mailboxes. (Add number 1)"',
     'Decoded: CLASSROOM 1! Go to Classroom 1.', 'Admin Office -> Next: Classroom 1',
     'Write only the first letters in a row.',
     'Letters: CLASSROOM. Add 1.',
     '', TRUE, 'Pretend to sign a secret document with a pen and your best villain smile.', 600, 150, 5),
    (g4, t_green, 4, 'CLUE G4', 'Classroom 1 — Scrambled Words',
     'Officer''s message: "Unscramble these letters: BLSAD. Hint: it is a lab with two letters before it."',
     'Unscrambled: DS LAB! Head to DS Lab.', 'Classroom 1 -> Next: DS Lab',
     'Letters: B L S A D. The lab has "D S" and "LAB".',
     'DS + LAB.',
     '', TRUE, 'Draw a stick-figure Professor on paper or a board and pose with it.', 650, 200, 5),
    (g5, t_green, 5, 'CLUE G5', 'DS Lab — Cipher (Caesar +1)',
     'Officer''s message: "Every letter moved ONE step forward. Move each back one step: HP UP DQFE CBDLTJEF"',
     'Decoded: GO TO CPED BACKSIDE! Your Evidence Fragment: GREEN.', 'DS Lab -> FINAL: CPED Backside',
     'D->C, H->G. Try the first word.',
     'First word: GO. Last word is a place at the back.',
     'GREEN — The forged pages in the CRIMSON-7 file were written in GREEN ink. Only one suspect carries a green pen.', TRUE, 'Everyone holds up something GREEN and smiles.', 750, 250, 5);

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES
    (g1, 'pin_code', 'Decode Atbash Cipher', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Upstairs Corridor","accepted_pins":["Upstairs Corridor","Upstairs","Upstair Corridor","Upstair","Upstairs Hall"],"hint":"Flip the alphabet: A=Z, B=Y, C=X..."}'::jsonb),
    (g2, 'pin_code', 'Solve Office Riddle', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Admin Office","accepted_pins":["Admin Office","Administration Office","AdminOffice","Admin"],"hint":"Which office did the Professor enter at 10:45 PM?"}'::jsonb),
    (g3, 'pin_code', 'First-Letter Acrostic', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Classroom 1","accepted_pins":["Classroom 1","Classroom1","Classroom One","Class Room 1","Class 1","CR 1","CR1"],"hint":"Take the first letter of each word and add 1."}'::jsonb),
    (g4, 'pin_code', 'Unscramble Lab', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"DS Lab","accepted_pins":["DS Lab","DSLab","D S Lab","Data Science Lab"],"hint":"Unscramble the 5 letters to name the lab."}'::jsonb),
    (g5, 'pin_code', 'Caesar +1 Destination', 'Type the final campus destination.', '{"prompt":"Final Destination:","secret_pin":"CPED Backside","accepted_pins":["CPED Backside","Go to CPED Backside","Backside of CPED","CPED Back","CPEDBackside","CPED"],"hint":"Shift each letter back by 1."}'::jsonb);

    -- ========================================================================
    -- ROUTE 4: TEAM GOLD (GOLD KEY TRAIL)
    -- ========================================================================
    INSERT INTO public.clues (id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text, location_hint, hint_1, hint_2, evidence_fragment, requires_photo_proof, photo_prompt, base_points, min_points, decay_per_min) VALUES
    (y1, t_gold, 1, 'CLUE Y1', 'Faculty Notice Board — Case Memory Riddle',
     'Officer''s message: "At 10:45 PM the Professor walked into this office alone with a folder. Which office was it? (Remember the briefing!)"',
     'Correct: ADMIN OFFICE! Go to the Admin Office.', 'Faculty Notice Board -> Next: Admin Office',
     'It is an office, not a lab.',
     'It starts with "Ad".',
     '', TRUE, 'Make a "WANTED" poster pose: serious faces, one person holding a sign with a made-up name.', 500, 150, 5),
    (y2, t_gold, 2, 'CLUE Y2', 'Admin Office — Cipher (ROT13)',
     'Officer''s message: "Each letter is moved 13 places. A<->N, B<->O..." Decode: TB GB QF YNO',
     'Decoded: GO TO DS LAB! Proceed to DS Lab.', 'Admin Office -> Next: DS Lab',
     'Try the first word: TB.',
     'T=G and B=O. Next word begins DS.',
     '', TRUE, 'Hold up an imaginary key (or a real one) and pose as a thief picking a lock.', 550, 150, 5),
    (y3, t_gold, 3, 'CLUE Y3', 'DS Lab — Ignore The X',
     'Officer''s message: "Noise got into the message. Remove every X." CXLXAXSXSXRXOXOXMX XTXWXO',
     'Decoded: CLASSROOM 2! Head to Classroom 2.', 'DS Lab -> Next: Classroom 2',
     'Delete every X, then spell it out.',
     'CLASSROOM TWO.',
     '', TRUE, 'Everyone stares at a computer screen with shocked faces. "Error: culprit not found!"', 600, 150, 5),
    (y4, t_gold, 4, 'CLUE Y4', 'Classroom 2 — Reversed Words',
     'Officer''s message: "Each word is written backwards." GNIKROWTEN BAL',
     'Decoded: NETWORKING LAB! Move to Networking Lab.', 'Classroom 2 -> Next: Networking Lab',
     'Read each word from its last letter.',
     'GNIKROWTEN = the first word of a lab name.',
     '', TRUE, 'Peek-a-boo: team peeks out from behind a door or wall.', 650, 200, 5),
    (y5, t_gold, 5, 'CLUE Y5', 'Networking Lab — Case Memory Riddle',
     'Officer''s message: "The Faculty Witness will testify at 3:00 PM. Where do they wait? (Hint: the place behind the department, 4 letters + backside.)"',
     'Correct: CPED BACKSIDE! Your Evidence Fragment: MASTER.', 'Networking Lab -> FINAL: CPED Backside',
     'Check the opening briefing in the app.',
     'CPED...',
     'MASTER — The Admin Office was opened at 11:29 PM with a MASTER KEY. Only one suspect owns one.', TRUE, 'Cross arms, wear sunglasses and pose like "Witness Protection" agents.', 750, 250, 5);

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES
    (y1, 'pin_code', 'Memory Riddle', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Admin Office","accepted_pins":["Admin Office","Administration Office","AdminOffice","Admin"],"hint":"Check the opening briefing for the 10:45 PM office."}'::jsonb),
    (y2, 'pin_code', 'Decode ROT13', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"DS Lab","accepted_pins":["DS Lab","Go to DS Lab","Go DS Lab","DSLab","Data Science Lab"],"hint":"Shift each letter by 13 places (A<->N, B<->O)."}'::jsonb),
    (y3, 'pin_code', 'Remove the X', 'Type the next campus location (use digit 2).', '{"prompt":"Next Location:","secret_pin":"Classroom 2","accepted_pins":["Classroom 2","Classroom2","Classroom Two","Class Room 2","Class Room Two","Class 2","CR 2","CR2"],"hint":"Delete every X from the message."}'::jsonb),
    (y4, 'pin_code', 'Reverse the Words', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Networking Lab","accepted_pins":["Networking Lab","Network Lab","NetworkingLab","NetworkLab"],"hint":"Read each word backwards."}'::jsonb),
    (y5, 'pin_code', 'Witness Location', 'Type the final campus destination.', '{"prompt":"Final Destination:","secret_pin":"CPED Backside","accepted_pins":["CPED Backside","Backside of CPED","CPED Back","CPEDBackside","CPED"],"hint":"Where the Faculty Witness is scheduled to testify."}'::jsonb);

    -- ========================================================================
    -- ROUTE 5: TEAM BLACK (BLACK CLOCK TRAIL)
    -- ========================================================================
    INSERT INTO public.clues (id, track_id, order_index, code_name, title, briefing_text, revealed_clue_text, location_hint, hint_1, hint_2, evidence_fragment, requires_photo_proof, photo_prompt, base_points, min_points, decay_per_min) VALUES
    (k1, t_black, 1, 'CLUE K1', 'Upstairs Corridor — Clock Riddle',
     'Officer''s message: "I have hands but cannot clap. I have a face but no eyes. At 11:00 PM I watched the Professor collapse. I stopped in the place where he fell. Go there."',
     'Correct: MAIN LOBBY! Go to the Main Lobby.', 'Upstairs Corridor -> Next: Main Lobby',
     'The riddle''s answer is a CLOCK.',
     'The Professor collapsed in the main entrance area.',
     '', TRUE, 'Everyone makes clock hands with arms showing 11:00.', 500, 150, 5),
    (k2, t_black, 2, 'CLUE K2', 'Main Lobby — Word Rebus',
     'Officer''s message: "Add the parts: a fisherman''s ____ (3 letters) + what you do at a job (4 letters) + ING + a friendly dog breed (3 letters)."',
     'Decoded: NETWORKING LAB! Proceed to Networking Lab.', 'Main Lobby -> Next: Networking Lab',
     'NET + WORK + ING + LAB.',
     'Put it together: NETWORKING LAB.',
     '', TRUE, 'Pretend to catch a fish with an invisible net. Show your best catch!', 550, 150, 5),
    (k3, t_black, 3, 'CLUE K3', 'Networking Lab — Board Riddle',
     'Officer''s message: "I speak without a mouth. Faculty pin papers on me. The Witness''s name will appear on me. Where am I?"',
     'Correct: FACULTY NOTICE BOARD! Head there now.', 'Networking Lab -> Next: Faculty Notice Board',
     'Think of a board with paper pinned.',
     'Notice + Board, with "Faculty" in front.',
     '', TRUE, 'Do a "town crier" pose: one person announces, others cheer.', 600, 150, 5),
    (k4, t_black, 4, 'CLUE K4', 'Faculty Notice Board — Number Riddle',
     'Officer''s message: "Count the letters in PROFESSOR. Subtract 7. That number is the classroom you want."',
     'Calculated: 9 - 7 = 2 -> CLASSROOM 2! Move to Classroom 2.', 'Faculty Notice Board -> Next: Classroom 2',
     'PROFESSOR has 9 letters.',
     '9 - 7 = 2.',
     '', TRUE, 'Freeze mid-run as if chasing the culprit.', 650, 200, 5),
    (k5, t_black, 5, 'CLUE K5', 'Classroom 2 — Scrambled Words',
     'Officer''s message: "Unscramble: KISBCEAD. Put CPED in front."',
     'Decoded: CPED BACKSIDE! Your Evidence Fragment: THERMOS.', 'Classroom 2 -> FINAL: CPED Backside',
     'The word means "the rear". It begins with B.',
     'BACKSIDE.',
     'THERMOS — At 2:15 PM a thermos of ''calming tea'' was delivered to the Faculty Witness at CPED Backside. The note was signed with a single letter: O.', TRUE, 'Whisper-chain selfie: one team member whispers a "secret" into another''s ear while the rest look suspicious.', 750, 250, 5);

    INSERT INTO public.minigames (clue_id, type, title, instructions, config) VALUES
    (k1, 'pin_code', 'Solve Clock Riddle', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Main Lobby","accepted_pins":["Main Lobby","Lobby","MainLobby","Main Hall"],"hint":"Where the Professor collapsed at 11:00 PM."}'::jsonb),
    (k2, 'pin_code', 'Solve Word Rebus', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Networking Lab","accepted_pins":["Networking Lab","Network Lab","NetworkingLab","NetworkLab"],"hint":"Solve each mini-clue and combine the parts."}'::jsonb),
    (k3, 'pin_code', 'Solve Board Riddle', 'Type the next campus location.', '{"prompt":"Next Location:","secret_pin":"Faculty Notice Board","accepted_pins":["Faculty Notice Board","Faculty Noticeboard","Notice Board","Noticeboard","Faculty Board"],"hint":"Where do faculty pin campus announcements?"}'::jsonb),
    (k4, 'pin_code', 'Solve Number Riddle', 'Type the next campus location (use digit 2).', '{"prompt":"Next Location:","secret_pin":"Classroom 2","accepted_pins":["Classroom 2","Classroom2","Classroom Two","Class Room 2","Class Room Two","Class 2","2","CR 2","CR2"],"hint":"Count the letters in PROFESSOR and subtract 7."}'::jsonb),
    (k5, 'pin_code', 'Unscramble Destination', 'Type the final campus destination.', '{"prompt":"Final Destination:","secret_pin":"CPED Backside","accepted_pins":["CPED Backside","Backside of CPED","CPED Back","CPEDBackside","CPED"],"hint":"Unscramble KISBCEAD and put CPED in front."}'::jsonb);
END $$;

-- D. Ensure RLS & service_role permissions are intact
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
