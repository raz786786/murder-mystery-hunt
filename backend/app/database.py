import base64
import uuid
from datetime import datetime, timezone
from typing import Any

from app.auth import hash_password, verify_password
from app.config import settings
from app.question_bank import DEFAULT_PERSONALITIES_BANK, DEFAULT_TRIVIA_BANK
from app.security import sanitize_postgrest_ilike


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class InMemoryRepository:
    """In-memory data store for local DEMO_MODE and automated pytest runs."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.event_settings: dict[str, Any] = {
            "id": 1,
            "event_title": "The Last Sip of CRIMSON-7",
            "event_subtitle": "The Professor collapsed after taking a sip from a mysterious cup. Uncover the truth before the trail goes cold.",
            "join_code": "NOIR2026",
            "is_active": True,
            "final_suspect": "Officer",
            "final_weapon": "Poisoned tea in a thermos",
            "final_location": "CPED Backside",
            "final_secret_code": "CRIMSON-7",
            "final_bonus_points": 1000,
            "gate_penalty_seconds": 5,
            "updated_at": utc_now_iso(),
        }

        admin_id = str(uuid.uuid4())
        self.users: dict[str, dict[str, Any]] = {
            admin_id: {
                "id": admin_id,
                "username": settings.ADMIN_USERNAME,
                "password_hash": hash_password(settings.ADMIN_PASSWORD),
                "role": "admin",
                "team_name": "Chief Investigator (Admin)",
                "members": "Society Organizers",
                "total_points": 0,
                "is_eliminated": False,
                "eliminated_at": None,
                "last_scored_at": None,
                "created_at": utc_now_iso(),
            }
        }

        self.tracks: dict[str, dict[str, Any]] = {}
        self.clues: dict[str, dict[str, Any]] = {}
        self.minigames: dict[str, dict[str, Any]] = {}  # keyed by clue_id
        self.team_progress: dict[tuple[str, str], dict[str, Any]] = {}  # (team_id, clue_id)
        self.photo_submissions: dict[str, dict[str, Any]] = {}
        self.final_accusations: list[dict[str, Any]] = []

        self._seed_clues()

    def _seed_clues(self) -> None:
        routes = [
            {
                "name": "Team Red — Route 1",
                "description": "Main Lobby -> IT Block -> Library -> Sports Ground -> CPED Backside",
                "color": "#C81D25",
                "created_at": "2026-01-01T00:00:01+00:00",
                "fragment": "WATER",
                "clues": [
                    ("CLUE R1", "Main Lobby — The Fatal Riddle",
                     "A riddle card sits beside the cup in the Main Lobby. Solve the riddle and general knowledge check to unlock your first location.",
                     "I hold keys that open no doors, and a space that holds no room. Seek the place where code is born.",
                     "IT Block — Ground Floor Corridor", "",
                     "Think of something on a desk with buttons and a spacebar.",
                     "Head to the building dedicated to computing and software.",
                     500, 150, 5, True, "Upload a team photo at the IT Block checkpoint holding your route marker.",
                     "trivia", "Riddle & Forensic Check", "Answer at least 2 of 3 questions to unseal the IT Block lead.",
                     {"pass_score": 2, "questions": [
                         {"id": "r1q1", "question": "I hold keys that open no doors, and a space that holds no room. What am I?", "options": ["Keyboard", "Locker", "Piano", "Compass"], "correct_index": 0},
                         {"id": "r1q2", "question": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Mercury"], "correct_index": 1},
                         {"id": "r1q3", "question": "What does CPU stand for?", "options": ["Central Processing Unit", "Computer Power Utility", "Core Program Unit", "Central Print Unit"], "correct_index": 0},
                     ]}),
                    ("CLUE R2", "IT Block — The Suspect Gallery",
                     "Security logs in the IT Block were wiped using an encrypted profile. Identify the famous scientific minds from the gallery to restore the witness note.",
                     "The Professor drank from a cup filled with coloured liquid — NOT tea. Only ONE person had access to the real thermos. Follow the trail of quiet words and open books.",
                     "Central Library — Reading Hall", "",
                     "Look for the two Nobel-winning physicists/inventors in the lineup.",
                     "The next campus stop is where thousands of books sit in silence.",
                     550, 150, 5, True, "Upload a team selfie outside the Central Library entrance.",
                     "photo_match", "Portrait Lineup Verification", "Select BOTH famous scientific pioneers from the gallery.",
                     {"prompt": "Select the 2 scientific pioneers:", "items": [
                         {"id": "p1", "name": "Albert Einstein", "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg", "is_correct": True},
                         {"id": "p2", "name": "Charlie Chaplin", "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg", "is_correct": False},
                         {"id": "p3", "name": "Nikola Tesla", "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg", "is_correct": True},
                         {"id": "p4", "name": "Wolfgang Mozart", "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg", "is_correct": False},
                     ]}),
                    ("CLUE R3", "Library — The Coded Note",
                     "A torn library slip hides a 4-digit locker code: First digit = wheels on a bicycle (2). Second = half a dozen (6). Third = sides on a triangle (3). Fourth = days in a week (7).",
                     "Look carefully at the Faculty Witness. They are smiling. Why is a witness smiling at a crime scene? Now move where teams run, whistle, and score.",
                     "Sports Ground — Main Pavilion", "",
                     "Combine the four single digits in order: 2, 6, 3, 7.",
                     "Head to the open field where outdoor matches are played.",
                     600, 180, 5, True, "Upload a team photo at the Sports Ground pavilion.",
                     "pin_code", "Library Slip Cipher", "Enter the 4-digit code decoded from the library slip.",
                     {"prompt": "Enter the 4-digit code:", "secret_pin": "2637", "hint": "2 wheels, 6 in half a dozen, 3 sides, 7 days."}),
                    ("CLUE R4", "Sports Ground — Witness Interrogation",
                     "A campus Witness near the Sports Ground holds the key to the next stage. Find them and obtain their 4-digit Clearance PIN.",
                     "The witness whispered: The Officer carried a thermos out the back door. Nothing inside was ordinary tea. Go behind where engineering machines are built.",
                     "CPED Backside — Engineering Rear Gate",
                     "Ask the designated Witness / Organizer wearing the Red Lanyard for the 4-digit PIN.",
                     "Look for the organizer wearing the Red Lanyard near the pavilion.",
                     "The final stop lies behind the CPED / Mechanical Engineering block.",
                     650, 200, 5, True, "Upload a team selfie WITH the Red Route Witness!",
                     "pin_code", "Witness Clearance PIN", "Enter the 4-digit PIN given by the live campus witness.",
                     {"prompt": "Enter Witness Clearance PIN:", "secret_pin": "4829", "hint": "Get the PIN directly from the Red Route Witness."}),
                    ("CLUE R5", "CPED Backside — The Final Lock",
                     "Behind CPED lies the final vault. Count the letters in CRIMSON (7) and subtract the number of letters in TEA (3) to unlock your Evidence Fragment.",
                     "Case File Sealed! Evidence Fragment #1 Unlocked: WATER. Take this fragment and your full deduction to the Final Accusation!",
                     "Final Accusation Terminal", "",
                     "CRIMSON has 7 letters. TEA has 3 letters.",
                     "Subtract 3 from 7 to get the single-digit lock code.",
                     750, 250, 5, False, "No photo required for the final lock.",
                     "pin_code", "CRIMSON Vault Lock", "Enter the numeric result of CRIMSON - TEA.",
                     {"prompt": "Enter Vault Lock Code:", "secret_pin": "4", "hint": "7 - 3 = 4."}),
                ],
            },
            {
                "name": "Team Blue — Route 2",
                "description": "Main Lobby -> Sports Ground -> Cafeteria -> Faculty Room -> CPED Backside",
                "color": "#3B82F6",
                "created_at": "2026-01-01T00:00:02+00:00",
                "fragment": "FRIEND",
                "clues": [
                    ("CLUE B1", "Main Lobby — The Open Field Lead",
                     "A torn match stub rests near the lobby desk. Solve the riddle & check to reveal your first campus checkpoint.",
                     "Where feet chase balls and cheers rise high, beneath the wide and open sky.",
                     "Sports Ground — Main Pavilion", "",
                     "Think of the outdoor grass arena on campus.",
                     "Head straight to the Sports Ground.",
                     500, 150, 5, True, "Upload a team photo at the Sports Ground checkpoint.",
                     "trivia", "Opening Riddle Check", "Answer at least 2 of 3 questions correctly.",
                     {"pass_score": 2, "questions": [
                         {"id": "b1q1", "question": "Where do feet chase balls beneath the open sky on campus?", "options": ["Sports Ground", "Server Room", "Basement", "Library"], "correct_index": 0},
                         {"id": "b1q2", "question": "How many continents are there on Earth?", "options": ["5", "6", "7", "8"], "correct_index": 2},
                         {"id": "b1q3", "question": "Which gas do plants absorb during photosynthesis?", "options": ["Carbon Dioxide", "Oxygen", "Nitrogen", "Helium"], "correct_index": 0},
                     ]}),
                    ("CLUE B2", "Sports Ground — Portrait Identification",
                     "A stadium pass fell near the bench. Identify BOTH iconic Cinema & Music legends to unlock the witness clue.",
                     "The Professor's tea was not bitter — it had NO poison taste at all. Look for the scent of food and chatter.",
                     "Campus Cafeteria — Patio Entrance", "",
                     "Pick Charlie Chaplin and Wolfgang Mozart.",
                     "Walk toward the main student dining area.",
                     550, 150, 5, True, "Upload a team selfie outside the Cafeteria.",
                     "photo_match", "Arts & Cinema Lineup", "Select BOTH icons of Cinema & Music.",
                     {"prompt": "Select the 2 icons of Cinema & Music:", "items": [
                         {"id": "bp1", "name": "Charlie Chaplin", "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg", "is_correct": True},
                         {"id": "bp2", "name": "Albert Einstein", "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg", "is_correct": False},
                         {"id": "bp3", "name": "Wolfgang Mozart", "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg", "is_correct": True},
                         {"id": "bp4", "name": "Nikola Tesla", "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg", "is_correct": False},
                     ]}),
                    ("CLUE B3", "Cafeteria — The Thermos Receipt",
                     "A crumpled receipt has a 4-digit PIN: Months in a year (12) followed by sides on a square (4) and eyes on a face (2) -> 1242.",
                     "Two people were near the kitchen that morning: the Professor and the Officer. Only ONE poured the real drink. Now go where teachers rest between classes.",
                     "Faculty Room — Corridor Noticeboard", "",
                     "Combine 12, 4, and 2 into a 4-digit PIN.",
                     "Head to the Faculty Room corridor.",
                     600, 180, 5, True, "Upload a team photo outside the Faculty Room corridor.",
                     "pin_code", "Cafeteria Receipt PIN", "Enter the 4-digit PIN decoded from the receipt.",
                     {"prompt": "Enter 4-digit PIN:", "secret_pin": "1242", "hint": "12 months + 4 sides + 2 eyes = 1242."}),
                    ("CLUE B4", "Faculty Room — Witness Testimony",
                     "Find the live Witness near the Faculty Room and enter their 4-digit Clearance PIN.",
                     "The Faculty Witness wrote all the clues for today's game. Think about that. Now head to the back of the engineering wing.",
                     "CPED Backside — Engineering Rear Gate",
                     "Ask the Blue Route Witness wearing the Blue Lanyard for the 4-digit PIN.",
                     "Locate the organizer wearing the Blue Lanyard.",
                     "Proceed to the rear of the CPED building.",
                     650, 200, 5, True, "Upload a team selfie WITH the Blue Route Witness!",
                     "pin_code", "Witness Clearance PIN", "Enter the 4-digit PIN from the Blue Route Witness.",
                     {"prompt": "Enter Witness PIN:", "secret_pin": "7315", "hint": "Ask the Blue Lanyard Witness."}),
                    ("CLUE B5", "CPED Backside — Final Lock",
                     "Count the letters in SIP (3) and multiply by 3 to unlock Evidence Fragment #2.",
                     "Evidence Fragment #2 Unlocked: FRIEND. Bring this fragment and your full deduction to the Final Accusation!",
                     "Final Accusation Terminal", "",
                     "SIP has 3 letters.",
                     "3 multiplied by 3 equals 9.",
                     750, 250, 5, False, "No photo required for the final lock.",
                     "pin_code", "Thermos Seal Lock", "Enter the result of 3 x 3.",
                     {"prompt": "Enter Seal Lock:", "secret_pin": "9", "hint": "3 x 3 = 9."}),
                ],
            },
            {
                "name": "Team Green — Route 3",
                "description": "Main Lobby -> Cafeteria -> Classroom 2 -> IT Block -> CPED Backside",
                "color": "#10B981",
                "created_at": "2026-01-01T00:00:03+00:00",
                "fragment": "GREEN",
                "clues": [
                    ("CLUE G1", "Main Lobby — Scent of Spice",
                     "A stained napkin lies beside the Professor's chair. Answer the riddle & trivia check to trace where it came from.",
                     "Warm plates, loud chatter, and the smell of tea. That is where your next clue waits.",
                     "Campus Cafeteria — Main Counter", "",
                     "Think of where students eat lunch and drink chai.",
                     "Go directly to the Campus Cafeteria.",
                     500, 150, 5, True, "Upload a team photo at the Campus Cafeteria.",
                     "trivia", "Cafeteria Lead Check", "Answer at least 2 of 3 questions correctly.",
                     {"pass_score": 2, "questions": [
                         {"id": "g1q1", "question": "Where on campus do warm plates, chatter, and tea come together?", "options": ["Cafeteria", "Parking Lot", "Auditorium", "Roof"], "correct_index": 0},
                         {"id": "g1q2", "question": "What is H2O commonly known as?", "options": ["Salt", "Water", "Oxygen", "Acid"], "correct_index": 1},
                         {"id": "g1q3", "question": "Which instrument has 88 keys?", "options": ["Guitar", "Violin", "Piano", "Flute"], "correct_index": 2},
                     ]}),
                    ("CLUE G2", "Cafeteria — The Tea Order",
                     "Identify BOTH Nobel scientists from the portrait gallery to unlock the tea stall log.",
                     "The Professor drank from a green cup, NOT the thermos. Now walk to the second room where students take notes.",
                     "Classroom 2 — Academic Wing", "",
                     "Select Albert Einstein and Nikola Tesla.",
                     "Look for Classroom number 2 in the Academic Wing.",
                     550, 150, 5, True, "Upload a team selfie outside Classroom 2.",
                     "photo_match", "Scientist Portrait Check", "Select BOTH Nobel scientists.",
                     {"prompt": "Select the 2 scientists:", "items": [
                         {"id": "gp1", "name": "Albert Einstein", "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg", "is_correct": True},
                         {"id": "gp2", "name": "Charlie Chaplin", "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg", "is_correct": False},
                         {"id": "gp3", "name": "Nikola Tesla", "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg", "is_correct": True},
                         {"id": "gp4", "name": "Wolfgang Mozart", "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg", "is_correct": False},
                     ]}),
                    ("CLUE G3", "Classroom 2 — The Whiteboard Cipher",
                     "On the desk sits a cipher: Letters in GREEN (5) + Letters in TEA (3) + Letters in SIP (3) + Letters in CUP (3) -> 5333.",
                     "If the Professor was never harmed, who IS the real target? Follow the wires and screens.",
                     "IT Block — Lab Corridor", "",
                     "Count the letters of GREEN (5), TEA (3), SIP (3), CUP (3).",
                     "Head to the IT Block where computers and servers hum.",
                     600, 180, 5, True, "Upload a team photo at the IT Block lab corridor.",
                     "pin_code", "Whiteboard Cipher", "Enter the 4-digit letter-count code.",
                     {"prompt": "Enter 4-digit code:", "secret_pin": "5333", "hint": "GREEN=5, TEA=3, SIP=3, CUP=3."}),
                    ("CLUE G4", "IT Block — Witness Interrogation",
                     "Meet the Green Route Witness near the IT Block and enter their 4-digit Clearance PIN.",
                     "Someone swapped the Professor's drink before he arrived. The real poison was in the thermos — meant for someone else. Go behind the engineering building.",
                     "CPED Backside — Engineering Rear Gate",
                     "Ask the Green Route Witness wearing the Green Lanyard for the PIN.",
                     "Look for the organizer wearing the Green Lanyard.",
                     "Proceed to CPED Backside.",
                     650, 200, 5, True, "Upload a team selfie WITH the Green Route Witness!",
                     "pin_code", "Witness Clearance PIN", "Enter the 4-digit PIN from the Green Route Witness.",
                     {"prompt": "Enter Witness PIN:", "secret_pin": "6194", "hint": "Ask the Green Lanyard Witness."}),
                    ("CLUE G5", "CPED Backside — Final Lock",
                     "What number comes at the end of the project codename CRIMSON-_?",
                     "Evidence Fragment #3 Unlocked: GREEN. Take this fragment to the Final Accusation!",
                     "Final Accusation Terminal", "",
                     "Look at the title of the entire case: CRIMSON-7.",
                     "The final digit is 7.",
                     750, 250, 5, False, "No photo required for the final lock.",
                     "pin_code", "CRIMSON-7 Final Digit", "Enter the single digit at the end of CRIMSON-_.",
                     {"prompt": "Enter Final Digit:", "secret_pin": "7", "hint": "CRIMSON-7."}),
                ],
            },
            {
                "name": "Team Gold — Route 4",
                "description": "Main Lobby -> Library -> Faculty Room -> Cafeteria -> CPED Backside",
                "color": "#D4A359",
                "created_at": "2026-01-01T00:00:04+00:00",
                "fragment": "MASTER",
                "clues": [
                    ("CLUE Y1", "Main Lobby — Whispering Pages",
                     "A bookmark slipped out of the Professor's briefcase. Solve the opening check to locate its shelf.",
                     "Thousands of pages, not a single voice. Enter in silence to find your next choice.",
                     "Central Library — Reference Section", "",
                     "Where do students study in total silence surrounded by books?",
                     "Head to the Central Library.",
                     500, 150, 5, True, "Upload a team photo outside the Central Library.",
                     "trivia", "Bookmark Check", "Answer at least 2 of 3 questions correctly.",
                     {"pass_score": 2, "questions": [
                         {"id": "y1q1", "question": "Where are thousands of pages kept in total silence?", "options": ["Central Library", "Cafeteria", "Sports Ground", "Gate"], "correct_index": 0},
                         {"id": "y1q2", "question": "Which country is home to the Great Wall?", "options": ["Japan", "China", "India", "Thailand"], "correct_index": 1},
                         {"id": "y1q3", "question": "How many hours are in two days?", "options": ["24", "36", "48", "72"], "correct_index": 2},
                     ]}),
                    ("CLUE Y2", "Library — Archive Lineup",
                     "Identify BOTH icons of Cinema & Music to unlock the archive bookmark.",
                     "A note inside the book says: Wait for the Officer. Do NOT trust the Faculty Witness. Now step where teachers gather.",
                     "Faculty Room — Main Entrance", "",
                     "Pick Charlie Chaplin and Wolfgang Mozart.",
                     "Walk to the Faculty Room.",
                     550, 150, 5, True, "Upload a team selfie outside the Faculty Room.",
                     "photo_match", "Archive Portrait Lineup", "Select BOTH icons of Cinema & Music.",
                     {"prompt": "Select the 2 icons of Cinema & Music:", "items": [
                         {"id": "yp1", "name": "Charlie Chaplin", "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg", "is_correct": True},
                         {"id": "yp2", "name": "Albert Einstein", "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg", "is_correct": False},
                         {"id": "yp3", "name": "Wolfgang Mozart", "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg", "is_correct": True},
                         {"id": "yp4", "name": "Nikola Tesla", "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg", "is_correct": False},
                     ]}),
                    ("CLUE Y3", "Faculty Room — Locker Code",
                     "A faculty locker bears the digits: Legs on a spider (8), wheels on a car (4), thumbs on a hand (2), and corners on a triangle (3) -> 8423.",
                     "Why did the Professor say YES to a fake poisoning? Because someone offered him something he could not refuse. Follow the smell of fresh tea.",
                     "Campus Cafeteria — Tea Counter", "",
                     "Combine 8, 4, 2, 3 in order.",
                     "Go to the Campus Cafeteria.",
                     600, 180, 5, True, "Upload a team photo at the Campus Cafeteria tea counter.",
                     "pin_code", "Faculty Locker Code", "Enter the 4-digit code.",
                     {"prompt": "Enter 4-digit code:", "secret_pin": "8423", "hint": "8 legs, 4 wheels, 2 thumbs, 3 corners."}),
                    ("CLUE Y4", "Cafeteria — Witness Interrogation",
                     "Find the Gold Route Witness at the Cafeteria and enter their 4-digit Clearance PIN.",
                     "The thermos was NOT brought by the Professor. Look for the person who had access to the backstage room. Go behind the engineering halls.",
                     "CPED Backside — Engineering Rear Gate",
                     "Ask the Gold Route Witness wearing the Gold Lanyard for the PIN.",
                     "Look for the organizer wearing the Gold Lanyard.",
                     "Head behind CPED to the Rear Gate.",
                     650, 200, 5, True, "Upload a team selfie WITH the Gold Route Witness!",
                     "pin_code", "Witness Clearance PIN", "Enter the 4-digit PIN from the Gold Route Witness.",
                     {"prompt": "Enter Witness PIN:", "secret_pin": "9042", "hint": "Ask the Gold Lanyard Witness."}),
                    ("CLUE Y5", "CPED Backside — Final Lock",
                     "Count the letters in OFFICER (7) and subtract 1 to unlock Evidence Fragment #4.",
                     "Evidence Fragment #4 Unlocked: MASTER. Proceed to the Final Accusation!",
                     "Final Accusation Terminal", "",
                     "OFFICER has 7 letters.",
                     "7 - 1 = 6.",
                     750, 250, 5, False, "No photo required for the final lock.",
                     "pin_code", "Master Seal Lock", "Enter the result of OFFICER (7) - 1.",
                     {"prompt": "Enter Seal Lock:", "secret_pin": "6", "hint": "7 - 1 = 6."}),
                ],
            },
            {
                "name": "Team Black — Route 5",
                "description": "Main Lobby -> Faculty Room -> Sports Ground -> Classroom 2 -> CPED Backside",
                "color": "#94A3B8",
                "created_at": "2026-01-01T00:00:05+00:00",
                "fragment": "THERMOS",
                "clues": [
                    ("CLUE K1", "Main Lobby — Behind Closed Doors",
                     "A staff keytag dropped near the lobby podium. Answer the check to trace its owner.",
                     "Behind closed doors where lectures are planned and coffee cups sit on wooden desks.",
                     "Faculty Room — Staff Corridor", "",
                     "Where do professors and staff prepare their classes?",
                     "Head to the Faculty Room.",
                     500, 150, 5, True, "Upload a team photo outside the Faculty Room.",
                     "trivia", "Staff Keytag Check", "Answer at least 2 of 3 questions correctly.",
                     {"pass_score": 2, "questions": [
                         {"id": "k1q1", "question": "Where do professors plan lectures behind closed doors?", "options": ["Faculty Room", "Sports Ground", "Canteen", "Parking"], "correct_index": 0},
                         {"id": "k1q2", "question": "What is the largest ocean on Earth?", "options": ["Atlantic", "Indian", "Pacific", "Arctic"], "correct_index": 2},
                         {"id": "k1q3", "question": "How many degrees are in a right angle?", "options": ["45", "90", "180", "360"], "correct_index": 1},
                     ]}),
                    ("CLUE K2", "Faculty Room — Suspect Gallery",
                     "Identify BOTH Nobel-winning scientists from the gallery to unlock the staff memo.",
                     "The Professor's hands were clean. The cup only held coloured water. Now go where teams run and the wind blows free.",
                     "Sports Ground — Main Pavilion", "",
                     "Select Albert Einstein and Nikola Tesla.",
                     "Walk out to the Sports Ground.",
                     550, 150, 5, True, "Upload a team selfie at the Sports Ground.",
                     "photo_match", "Staff Memo Portrait Check", "Select BOTH Nobel scientists.",
                     {"prompt": "Select the 2 scientists:", "items": [
                         {"id": "kp1", "name": "Albert Einstein", "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg", "is_correct": True},
                         {"id": "kp2", "name": "Charlie Chaplin", "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg", "is_correct": False},
                         {"id": "kp3", "name": "Nikola Tesla", "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg", "is_correct": True},
                         {"id": "kp4", "name": "Wolfgang Mozart", "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg", "is_correct": False},
                     ]}),
                    ("CLUE K3", "Sports Ground — Bench Cipher",
                     "Carved into the pavilion bench: Letters in BLACK (5), letters in ROUTE (5), digits in 7 (1), sides on a triangle (3) -> 5513.",
                     "Who knew every team's route before the game even started? Only the person running it. Walk back inside to the second classroom.",
                     "Classroom 2 — Academic Wing", "",
                     "Combine 5, 5, 1, 3 in order.",
                     "Go inside to Classroom 2.",
                     600, 180, 5, True, "Upload a team photo outside Classroom 2.",
                     "pin_code", "Pavilion Bench Cipher", "Enter the 4-digit cipher.",
                     {"prompt": "Enter 4-digit code:", "secret_pin": "5513", "hint": "BLACK=5, ROUTE=5, 1 digit, 3 sides."}),
                    ("CLUE K4", "Classroom 2 — Witness Interrogation",
                     "Count the letters in PROFESSOR. Subtract 7. Ask the Black Route Witness for the 4-digit Clearance PIN to confirm!",
                     "Room 2 holds the final piece before the truth. Everything points behind the engineering block. Go there now.",
                     "CPED Backside — Engineering Rear Gate",
                     "Ask the Black Route Witness wearing the Black/Silver Lanyard for the PIN (Classroom 2 confirmed: PROFESSOR=9 - 7 = 2).",
                     "PROFESSOR has 9 letters. 9 - 7 = 2 (Classroom 2). Find the Black Lanyard Witness.",
                     "Proceed to CPED Backside.",
                     650, 200, 5, True, "Upload a team selfie WITH the Black Route Witness!",
                     "pin_code", "Witness Clearance PIN", "Enter the 4-digit PIN from the Black Route Witness.",
                     {"prompt": "Enter Witness PIN:", "secret_pin": "3581", "hint": "Ask the Black/Silver Lanyard Witness."}),
                    ("CLUE K5", "CPED Backside — Final Lock",
                     "How many total clues did your squad complete on this route (including this one)?",
                     "Evidence Fragment #5 Unlocked: THERMOS. All pieces point to the Final Accusation!",
                     "Final Accusation Terminal", "",
                     "Count the clues from K1 to K5.",
                     "There are 5 clues on your route.",
                     750, 250, 5, False, "No photo required for the final lock.",
                     "pin_code", "Route Completion Lock", "Enter the number of clues in your route.",
                     {"prompt": "Enter Number of Clues:", "secret_pin": "5", "hint": "K1 through K5 = 5."}),
                ],
            },
        ]

        for route in routes:
            tid = str(uuid.uuid4())
            self.tracks[tid] = {
                "id": tid,
                "name": route["name"],
                "description": route["description"],
                "color": route["color"],
                "is_active": True,
                "created_at": route["created_at"],
            }
            for order_idx, item in enumerate(route["clues"], start=1):
                (
                    code_name, title, briefing, revealed, loc_hint, fac_hint,
                    h1, h2, base_pts, min_pts, decay, req_photo, photo_prompt,
                    mg_type, mg_title, mg_instr, mg_cfg
                ) = item
                cid = str(uuid.uuid4())
                self.clues[cid] = {
                    "id": cid,
                    "track_id": tid,
                    "order_index": order_idx,
                    "code_name": code_name,
                    "title": title,
                    "briefing_text": briefing,
                    "revealed_clue_text": revealed,
                    "location_hint": loc_hint,
                    "faculty_contact_hint": fac_hint,
                    "hint_1": h1,
                    "hint_2": h2,
                    "evidence_fragment": route["fragment"] if order_idx == len(route["clues"]) else "",
                    "requires_photo_proof": req_photo,
                    "photo_prompt": photo_prompt,
                    "base_points": base_pts,
                    "min_points": min_pts,
                    "decay_per_min": decay,
                    "created_at": route["created_at"],
                }
                self.minigames[cid] = {
                    "id": str(uuid.uuid4()),
                    "clue_id": cid,
                    "type": mg_type,
                    "title": mg_title,
                    "instructions": mg_instr,
                    "config": mg_cfg,
                }

    # --- Settings ---
    def get_event_settings(self) -> dict[str, Any]:
        return dict(self.event_settings)

    def update_event_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        self.event_settings.update({k: v for k, v in updates.items() if v is not None})
        self.event_settings["updated_at"] = utc_now_iso()
        return dict(self.event_settings)

    # --- Users ---
    def ensure_admin_exists(self) -> None:
        existing = self.get_user_by_username(settings.ADMIN_USERNAME)
        if not existing:
            uid = str(uuid.uuid4())
            self.users[uid] = {
                "id": uid,
                "username": settings.ADMIN_USERNAME,
                "password_hash": hash_password(settings.ADMIN_PASSWORD),
                "role": "admin",
                "team_name": "Chief Investigator (Admin)",
                "members": "Society Organizers",
                "total_points": 0,
                "is_eliminated": False,
                "eliminated_at": None,
                "last_scored_at": None,
                "created_at": utc_now_iso(),
            }
        elif not verify_password(settings.ADMIN_PASSWORD, existing["password_hash"]):
            self.update_user(existing["id"], {"password_hash": hash_password(settings.ADMIN_PASSWORD)})

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        u_lower = username.strip().lower()
        for user in self.users.values():
            if user["username"].lower() == u_lower:
                return dict(user)
        return None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        u = self.users.get(str(user_id))
        return dict(u) if u else None

    def create_user(self, data: dict[str, Any]) -> dict[str, Any]:
        uid = str(uuid.uuid4())
        user = {
            "id": uid,
            "username": data["username"].strip(),
            "password_hash": data["password_hash"],
            "role": data["role"],
            "team_name": data.get("team_name"),
            "members": data.get("members", ""),
            "track_id": data.get("track_id"),
            "game_unlocked": data.get("game_unlocked", False),
            "total_points": 0,
            "is_eliminated": False,
            "eliminated_at": None,
            "last_scored_at": None,
            "created_at": utc_now_iso(),
        }
        self.users[uid] = user
        return dict(user)

    def list_teams(self) -> list[dict[str, Any]]:
        teams = [dict(u) for u in self.users.values() if u["role"] == "team"]
        teams.sort(
            key=lambda t: (
                t["is_eliminated"],
                -t["total_points"],
                t["last_scored_at"] or "9999-12-31T00:00:00+00:00",
            )
        )
        return teams

    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        if user_id not in self.users:
            return None
        self.users[user_id].update(updates)
        return dict(self.users[user_id])

    def delete_user(self, user_id: str) -> bool:
        if user_id not in self.users:
            return False
        del self.users[user_id]
        for key in [k for k in self.team_progress if k[0] == user_id]:
            del self.team_progress[key]
        for pid in [p for p, sub in self.photo_submissions.items() if sub.get("team_id") == user_id]:
            del self.photo_submissions[pid]
        self.final_accusations = [a for a in self.final_accusations if a.get("team_id") != user_id]
        return True

    def count_clue_order_completions(self, order_index: int, exclude_team_id: str | None = None) -> int:
        matching_clue_ids = {cid for cid, c in self.clues.items() if c.get("order_index") == order_index}
        return sum(
            1
            for (tid, cid), prog in self.team_progress.items()
            if cid in matching_clue_ids and prog.get("completed_at") and tid != exclude_team_id
        )

    # --- Tracks (Workflows) ---
    def list_tracks(self) -> list[dict[str, Any]]:
        tracks = sorted(self.tracks.values(), key=lambda t: t["created_at"])
        return [dict(t) for t in tracks]

    def get_track(self, track_id: str) -> dict[str, Any] | None:
        t = self.tracks.get(str(track_id))
        return dict(t) if t else None

    def create_track(self, data: dict[str, Any]) -> dict[str, Any]:
        tid = str(uuid.uuid4())
        track = {
            "id": tid,
            "name": data["name"].strip(),
            "description": data.get("description", "").strip(),
            "color": data.get("color", "#C81D25"),
            "is_active": data.get("is_active", True),
            "created_at": utc_now_iso(),
        }
        self.tracks[tid] = track
        return dict(track)

    def update_track(self, track_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        if track_id not in self.tracks:
            return None
        clean = {k: v for k, v in updates.items() if v is not None}
        if "name" in clean:
            clean["name"] = clean["name"].strip()
        if "description" in clean:
            clean["description"] = clean["description"].strip()
        self.tracks[track_id].update(clean)
        return dict(self.tracks[track_id])

    def delete_track(self, track_id: str) -> bool:
        if track_id not in self.tracks:
            return False
        del self.tracks[track_id]
        for cid in [c["id"] for c in self.clues.values() if c.get("track_id") == track_id]:
            self.clues.pop(cid, None)
            self.minigames.pop(cid, None)
        return True

    def clone_track(self, source_track_id: str, new_name: str, description: str, color: str) -> dict[str, Any] | None:
        if source_track_id not in self.tracks:
            return None
        new_track = self.create_track({"name": new_name, "description": description, "color": color, "is_active": True})
        source_clues = self.list_clues(track_id=source_track_id)
        for c in source_clues:
            clue_copy = {
                k: v for k, v in c.items() if k not in ("id", "created_at", "minigame")
            }
            clue_copy["track_id"] = new_track["id"]
            mg = c.get("minigame")
            mg_copy = (
                {k: v for k, v in mg.items() if k not in ("id", "clue_id", "created_at")}
                if mg
                else {"type": "pin_code", "title": "PIN Challenge", "instructions": "Enter PIN", "config": {"secret_pin": "1234"}}
            )
            self.create_clue_with_minigame(clue_copy, mg_copy)
        return new_track

    def pick_next_round_robin_track_id(self) -> str | None:
        active_tracks = [t for t in self.list_tracks() if t.get("is_active", True)]
        if not active_tracks:
            all_tracks = self.list_tracks()
            return all_tracks[0]["id"] if all_tracks else None
        teams = self.list_teams()
        counts = {t["id"]: 0 for t in active_tracks}
        for tm in teams:
            tid = tm.get("track_id")
            if tid in counts:
                counts[tid] += 1
        return min(active_tracks, key=lambda t: counts[t["id"]])["id"]

    # --- Clues & Minigames ---
    def list_clues(self, track_id: str | None = None) -> list[dict[str, Any]]:
        raw = list(self.clues.values())
        if track_id is not None:
            raw = [c for c in raw if c.get("track_id") == track_id]
        clues = sorted(raw, key=lambda c: (c.get("track_id") or "", c["order_index"]))
        result = []
        for c in clues:
            item = dict(c)
            mg = self.minigames.get(c["id"])
            item["minigame"] = dict(mg) if mg else None
            result.append(item)
        return result

    def get_clue(self, clue_id: str) -> dict[str, Any] | None:
        c = self.clues.get(str(clue_id))
        if not c:
            return None
        item = dict(c)
        mg = self.minigames.get(c["id"])
        item["minigame"] = dict(mg) if mg else None
        return item

    def create_clue_with_minigame(self, clue_data: dict[str, Any], minigame_data: dict[str, Any]) -> dict[str, Any]:
        cid = str(uuid.uuid4())
        clue = {**clue_data, "id": cid, "created_at": utc_now_iso()}
        self.clues[cid] = clue
        mg = {**minigame_data, "id": str(uuid.uuid4()), "clue_id": cid}
        self.minigames[cid] = mg
        return {**clue, "minigame": mg}

    def update_clue_with_minigame(
        self, clue_id: str, clue_updates: dict[str, Any], minigame_updates: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        if clue_id not in self.clues:
            return None
        self.clues[clue_id].update({k: v for k, v in clue_updates.items() if v is not None})
        if minigame_updates is not None:
            existing_mg = self.minigames.get(clue_id)
            mg_id = existing_mg["id"] if existing_mg else str(uuid.uuid4())
            self.minigames[clue_id] = {**minigame_updates, "id": mg_id, "clue_id": clue_id}
        return self.get_clue(clue_id)

    def delete_clue(self, clue_id: str) -> bool:
        if clue_id not in self.clues:
            return False
        del self.clues[clue_id]
        self.minigames.pop(clue_id, None)
        return True

    # --- Team Progress ---
    def get_team_progress_list(self, team_id: str) -> list[dict[str, Any]]:
        return [dict(p) for (tid, _), p in self.team_progress.items() if tid == team_id]

    def get_progress(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        p = self.team_progress.get((team_id, clue_id))
        return dict(p) if p else None

    def upsert_progress(self, team_id: str, clue_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        key = (team_id, clue_id)
        if key not in self.team_progress:
            self.team_progress[key] = {
                "id": str(uuid.uuid4()),
                "team_id": team_id,
                "clue_id": clue_id,
                "unlocked_at": utc_now_iso(),
                "gate_passed_at": None,
                "gate_locked_until": None,
                "minigame_solved_at": None,
                "completed_at": None,
                "points_awarded": 0,
            }
        self.team_progress[key].update(updates)
        return dict(self.team_progress[key])

    # --- Photo Submissions ---
    def create_photo_submission(self, data: dict[str, Any]) -> dict[str, Any]:
        pid = str(uuid.uuid4())
        sub = {
            "id": pid,
            "team_id": data["team_id"],
            "clue_id": data["clue_id"],
            "image_url": data["image_url"],
            "caption": data.get("caption", ""),
            "status": "pending",
            "admin_note": "",
            "submitted_at": utc_now_iso(),
            "reviewed_at": None,
            "reviewed_by": None,
        }
        self.photo_submissions[pid] = sub
        return dict(sub)

    def get_latest_photo_submission(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        matches = [
            s for s in self.photo_submissions.values() if s["team_id"] == team_id and s["clue_id"] == clue_id
        ]
        if not matches:
            return None
        matches.sort(key=lambda s: s["submitted_at"], reverse=True)
        return dict(matches[0])

    def list_photo_submissions(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        subs = list(self.photo_submissions.values())
        if status_filter:
            subs = [s for s in subs if s["status"] == status_filter]
        subs.sort(key=lambda s: s["submitted_at"], reverse=True)
        return [dict(s) for s in subs]

    def get_photo_submission(self, submission_id: str) -> dict[str, Any] | None:
        s = self.photo_submissions.get(submission_id)
        return dict(s) if s else None

    def update_photo_submission(self, submission_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        if submission_id not in self.photo_submissions:
            return None
        self.photo_submissions[submission_id].update(updates)
        return dict(self.photo_submissions[submission_id])

    # --- Final Accusations ---
    def create_final_accusation(self, data: dict[str, Any]) -> dict[str, Any]:
        rec = {
            "id": str(uuid.uuid4()),
            **data,
            "submitted_at": utc_now_iso(),
        }
        self.final_accusations.append(rec)
        return dict(rec)

    def get_team_accusations(self, team_id: str) -> list[dict[str, Any]]:
        return [dict(a) for a in self.final_accusations if a["team_id"] == team_id]

    def list_final_accusations(self) -> list[dict[str, Any]]:
        return sorted([dict(a) for a in self.final_accusations], key=lambda a: a["submitted_at"], reverse=True)

    # --- File Storage (Demo mode uses data URI) ---
    def upload_image(self, bucket: str, filename: str, content: bytes, content_type: str) -> str:
        b64 = base64.b64encode(content).decode("ascii")
        mime = content_type or "image/jpeg"
        return f"data:{mime};base64,{b64}"


class SupabaseRepository:
    """Production repository backed by Supabase PostgREST + Storage via lightweight httpx."""

    def __init__(self) -> None:
        import httpx

        self.base_url = settings.SUPABASE_URL.rstrip("/")
        self.key = settings.SUPABASE_SERVICE_KEY
        self.http = httpx.Client(
            base_url=self.base_url,
            headers={
                "apikey": self.key,
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Prefer": "return=representation",
            },
            timeout=15.0,
        )

    def _rest(
        self,
        method: str,
        table: str,
        params: dict[str, str] | None = None,
        json_body: Any = None,
    ) -> list[dict[str, Any]]:
        res = self.http.request(method, f"/rest/v1/{table}", params=params, json=json_body)
        if not res.is_success:
            raise RuntimeError(f"Supabase REST {method} {table} failed ({res.status_code}): {res.text}")
        if not res.text:
            return []
        data = res.json()
        return data if isinstance(data, list) else [data]

    def ensure_admin_exists(self) -> None:
        existing = self.get_user_by_username(settings.ADMIN_USERNAME)
        if not existing:
            self.create_user(
                {
                    "username": settings.ADMIN_USERNAME,
                    "password_hash": hash_password(settings.ADMIN_PASSWORD),
                    "role": "admin",
                    "team_name": "Chief Investigator (Admin)",
                    "members": "Society Organizers",
                }
            )
        elif not verify_password(settings.ADMIN_PASSWORD, existing["password_hash"]):
            self.update_user(existing["id"], {"password_hash": hash_password(settings.ADMIN_PASSWORD)})

    def get_event_settings(self) -> dict[str, Any]:
        rows = self._rest("GET", "event_settings", params={"id": "eq.1", "select": "*"})
        if rows:
            return rows[0]
        default_row = {
            "id": 1,
            "event_title": "The Crimson Gala — Murder Mystery Hunt",
            "event_subtitle": "Follow the clues and unmask the killer.",
            "join_code": "NOIR2026",
            "is_active": True,
            "final_suspect": "Dr. Julian Vance",
            "final_weapon": "Poisoned Chalice",
            "final_location": "Grand Library",
            "final_secret_code": "CRIMSON-7",
            "final_bonus_points": 1000,
        }
        return self._rest("POST", "event_settings", json_body=default_row)[0]

    def update_event_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        clean = {k: v for k, v in updates.items() if v is not None}
        clean["updated_at"] = utc_now_iso()
        return self._rest("PATCH", "event_settings", params={"id": "eq.1"}, json_body=clean)[0]

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        safe_user = sanitize_postgrest_ilike(username)
        if not safe_user:
            return None
        rows = self._rest(
            "GET",
            "users",
            params={"username": f"ilike.{safe_user}", "select": "*"},
        )
        return rows[0] if rows else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        rows = self._rest("GET", "users", params={"id": f"eq.{user_id}", "select": "*"})
        return rows[0] if rows else None

    def create_user(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "username": data["username"].strip(),
            "password_hash": data["password_hash"],
            "role": data["role"],
            "team_name": data.get("team_name"),
            "members": data.get("members", ""),
        }
        if data.get("track_id"):
            payload["track_id"] = data["track_id"]
        return self._rest("POST", "users", json_body=payload)[0]

    def list_teams(self) -> list[dict[str, Any]]:
        teams = self._rest("GET", "users", params={"role": "eq.team", "select": "*"})
        teams.sort(
            key=lambda t: (
                t.get("is_eliminated", False),
                -t.get("total_points", 0),
                t.get("last_scored_at") or "9999-12-31T00:00:00+00:00",
            )
        )
        return teams

    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        rows = self._rest("PATCH", "users", params={"id": f"eq.{user_id}"}, json_body=updates)
        return rows[0] if rows else None

    def delete_user(self, user_id: str) -> bool:
        rows = self._rest("DELETE", "users", params={"id": f"eq.{user_id}"})
        return bool(rows)

    def count_clue_order_completions(self, order_index: int, exclude_team_id: str | None = None) -> int:
        clues = self._rest("GET", "clues", params={"order_index": f"eq.{order_index}", "select": "id"})
        matching_ids = {c["id"] for c in clues}
        if not matching_ids:
            return 0
        progs = self._rest(
            "GET",
            "team_progress",
            params={"completed_at": "not.is.null", "select": "team_id,clue_id"},
        )
        return sum(
            1 for p in progs if p.get("clue_id") in matching_ids and p.get("team_id") != exclude_team_id
        )

    # --- Tracks (Workflows) ---
    def list_tracks(self) -> list[dict[str, Any]]:
        return self._rest("GET", "tracks", params={"select": "*", "order": "created_at.asc"})

    def get_track(self, track_id: str) -> dict[str, Any] | None:
        rows = self._rest("GET", "tracks", params={"id": f"eq.{track_id}", "select": "*"})
        return rows[0] if rows else None

    def create_track(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "name": data["name"].strip(),
            "description": data.get("description", "").strip(),
            "color": data.get("color", "#C81D25"),
            "is_active": data.get("is_active", True),
        }
        return self._rest("POST", "tracks", json_body=payload)[0]

    def update_track(self, track_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        clean = {k: v for k, v in updates.items() if v is not None}
        if "name" in clean:
            clean["name"] = clean["name"].strip()
        if "description" in clean:
            clean["description"] = clean["description"].strip()
        if not clean:
            return self.get_track(track_id)
        rows = self._rest("PATCH", "tracks", params={"id": f"eq.{track_id}"}, json_body=clean)
        return rows[0] if rows else None

    def delete_track(self, track_id: str) -> bool:
        rows = self._rest("DELETE", "tracks", params={"id": f"eq.{track_id}"})
        return bool(rows)

    def clone_track(self, source_track_id: str, new_name: str, description: str, color: str) -> dict[str, Any] | None:
        if not self.get_track(source_track_id):
            return None
        new_track = self.create_track({"name": new_name, "description": description, "color": color, "is_active": True})
        source_clues = self.list_clues(track_id=source_track_id)
        for c in source_clues:
            clue_copy = {
                k: v for k, v in c.items() if k not in ("id", "created_at", "minigame")
            }
            clue_copy["track_id"] = new_track["id"]
            mg = c.get("minigame")
            mg_copy = (
                {k: v for k, v in mg.items() if k not in ("id", "clue_id", "created_at")}
                if mg
                else {"type": "pin_code", "title": "PIN Challenge", "instructions": "Enter PIN", "config": {"secret_pin": "1234"}}
            )
            self.create_clue_with_minigame(clue_copy, mg_copy)
        return new_track

    def pick_next_round_robin_track_id(self) -> str | None:
        tracks = self.list_tracks()
        active_tracks = [t for t in tracks if t.get("is_active", True)]
        if not active_tracks:
            return tracks[0]["id"] if tracks else None
        teams = self.list_teams()
        counts = {t["id"]: 0 for t in active_tracks}
        for tm in teams:
            tid = tm.get("track_id")
            if tid in counts:
                counts[tid] += 1
        return min(active_tracks, key=lambda t: counts[t["id"]])["id"]

    def list_clues(self, track_id: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, str] = {"select": "*", "order": "order_index.asc"}
        if track_id is not None:
            params["track_id"] = f"eq.{track_id}"
        clues = self._rest("GET", "clues", params=params)
        mgs = self._rest("GET", "minigames", params={"select": "*"})
        mg_by_clue = {m["clue_id"]: m for m in mgs}
        for c in clues:
            c["minigame"] = mg_by_clue.get(c["id"])
        return clues

    def get_clue(self, clue_id: str) -> dict[str, Any] | None:
        rows = self._rest("GET", "clues", params={"id": f"eq.{clue_id}", "select": "*"})
        if not rows:
            return None
        clue = rows[0]
        mgs = self._rest("GET", "minigames", params={"clue_id": f"eq.{clue_id}", "select": "*"})
        clue["minigame"] = mgs[0] if mgs else None
        return clue

    def create_clue_with_minigame(self, clue_data: dict[str, Any], minigame_data: dict[str, Any]) -> dict[str, Any]:
        clue = self._rest("POST", "clues", json_body=clue_data)[0]
        mg = self._rest("POST", "minigames", json_body={**minigame_data, "clue_id": clue["id"]})[0]
        clue["minigame"] = mg
        return clue

    def update_clue_with_minigame(
        self, clue_id: str, clue_updates: dict[str, Any], minigame_updates: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        clean_clue = {k: v for k, v in clue_updates.items() if v is not None}
        if clean_clue:
            self._rest("PATCH", "clues", params={"id": f"eq.{clue_id}"}, json_body=clean_clue)
        if minigame_updates is not None:
            existing = self._rest("GET", "minigames", params={"clue_id": f"eq.{clue_id}", "select": "id"})
            if existing:
                self._rest("PATCH", "minigames", params={"clue_id": f"eq.{clue_id}"}, json_body=minigame_updates)
            else:
                self._rest("POST", "minigames", json_body={**minigame_updates, "clue_id": clue_id})
        return self.get_clue(clue_id)

    def delete_clue(self, clue_id: str) -> bool:
        rows = self._rest("DELETE", "clues", params={"id": f"eq.{clue_id}"})
        return bool(rows)

    def get_team_progress_list(self, team_id: str) -> list[dict[str, Any]]:
        return self._rest("GET", "team_progress", params={"team_id": f"eq.{team_id}", "select": "*"})

    def get_progress(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        rows = self._rest(
            "GET",
            "team_progress",
            params={"team_id": f"eq.{team_id}", "clue_id": f"eq.{clue_id}", "select": "*"},
        )
        return rows[0] if rows else None

    def upsert_progress(self, team_id: str, clue_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_progress(team_id, clue_id)
        if existing:
            return self._rest("PATCH", "team_progress", params={"id": f"eq.{existing['id']}"}, json_body=updates)[0]
        payload = {"team_id": team_id, "clue_id": clue_id, "unlocked_at": utc_now_iso(), **updates}
        return self._rest("POST", "team_progress", json_body=payload)[0]

    def create_photo_submission(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._rest("POST", "photo_submissions", json_body=data)[0]

    def get_latest_photo_submission(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        rows = self._rest(
            "GET",
            "photo_submissions",
            params={
                "team_id": f"eq.{team_id}",
                "clue_id": f"eq.{clue_id}",
                "select": "*",
                "order": "submitted_at.desc",
                "limit": "1",
            },
        )
        return rows[0] if rows else None

    def list_photo_submissions(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, str] = {"select": "*", "order": "submitted_at.desc"}
        if status_filter:
            params["status"] = f"eq.{status_filter}"
        return self._rest("GET", "photo_submissions", params=params)

    def get_photo_submission(self, submission_id: str) -> dict[str, Any] | None:
        rows = self._rest("GET", "photo_submissions", params={"id": f"eq.{submission_id}", "select": "*"})
        return rows[0] if rows else None

    def update_photo_submission(self, submission_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        rows = self._rest("PATCH", "photo_submissions", params={"id": f"eq.{submission_id}"}, json_body=updates)
        return rows[0] if rows else None

    def create_final_accusation(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._rest("POST", "final_accusations", json_body=data)[0]

    def get_team_accusations(self, team_id: str) -> list[dict[str, Any]]:
        return self._rest("GET", "final_accusations", params={"team_id": f"eq.{team_id}", "select": "*"})

    def list_final_accusations(self) -> list[dict[str, Any]]:
        return self._rest("GET", "final_accusations", params={"select": "*", "order": "submitted_at.desc"})

    def upload_image(self, bucket: str, filename: str, content: bytes, content_type: str) -> str:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
        path = f"{uuid.uuid4()}.{ext}"
        res = self.http.post(
            f"/storage/v1/object/{bucket}/{path}",
            content=content,
            headers={
                "apikey": self.key,
                "Authorization": f"Bearer {self.key}",
                "Content-Type": content_type or "image/jpeg",
                "x-upsert": "true",
            },
        )
        if not res.is_success:
            raise RuntimeError(f"Supabase Storage upload failed ({res.status_code}): {res.text}")
        return f"{self.base_url}/storage/v1/object/public/{bucket}/{path}"


_repo_instance: InMemoryRepository | SupabaseRepository | None = None


def get_repo() -> InMemoryRepository | SupabaseRepository:
    global _repo_instance
    if _repo_instance is None:
        if settings.use_supabase:
            _repo_instance = SupabaseRepository()
        else:
            _repo_instance = InMemoryRepository()
        _repo_instance.ensure_admin_exists()
    return _repo_instance
