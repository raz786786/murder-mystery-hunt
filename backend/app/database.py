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
            "event_title": "The Crimson Gala — Murder Mystery Hunt",
            "event_subtitle": "Lord Alistair Blackwood was found dead at midnight. Follow the trail, interrogate witnesses, and unmask the killer.",
            "join_code": "NOIR2026",
            "is_active": True,
            "final_suspect": "Dr. Julian Vance",
            "final_weapon": "Poisoned Chalice",
            "final_location": "Grand Library",
            "final_secret_code": "CRIMSON-7",
            "final_bonus_points": 1000,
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
        now = utc_now_iso()
        track_a_id = str(uuid.uuid4())
        track_b_id = str(uuid.uuid4())
        self.tracks[track_a_id] = {
            "id": track_a_id,
            "name": "Track A — Crimson Trail",
            "description": "Courtyard -> Science Wing -> Faculty Lounge -> Library Archway",
            "color": "#C81D25",
            "is_active": True,
            "created_at": "2026-01-01T00:00:01+00:00",
        }
        self.tracks[track_b_id] = {
            "id": track_b_id,
            "name": "Track B — Shadow Trail",
            "description": "Auditorium -> Cafeteria Patio -> Admin Block Witness -> Clock Tower",
            "color": "#D4A359",
            "is_active": True,
            "created_at": "2026-01-01T00:00:02+00:00",
        }

        c1, c2, c3, c4 = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
        b1, b2, b3, b4 = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
        seed_clues = [
            {
                "id": c1,
                "track_id": track_a_id,
                "order_index": 1,
                "code_name": "CASE FILE #01",
                "title": "The Midnight Toast",
                "briefing_text": "Lord Blackwood collapsed moments after raising his silver goblet at the gala. Forensics found traces of a rare botanical toxin — unlock the toxicology report by proving your detective instincts.",
                "revealed_clue_text": "Toxicology confirms the poison was slipped into a chaliced drink in the Grand Library. A torn guest list points to the Main Courtyard noticeboard. Find the crimson envelope marked #01.",
                "location_hint": "Main Courtyard — Near the Noticeboard Pillar",
                "faculty_contact_hint": "",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team selfie holding the Crimson Envelope #01 found at the Main Courtyard.",
                "base_points": 500,
                "min_points": 150,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": c2,
                "track_id": track_a_id,
                "order_index": 2,
                "code_name": "CASE FILE #02",
                "title": "The Gallery of Suspects",
                "briefing_text": "Security footage caught a shadowy figure admiring portraits of famous historical minds right before the blackout. Identify the exact personalities referenced in the victim's ciphered diary.",
                "revealed_clue_text": "Behind the portrait frame, investigators discovered a keycard stamped 'FACULTY ARCHIVE'. The killer has medical training and goes by the title 'Doctor'. Proceed to the Science Wing lobby and locate the red ribbon.",
                "location_hint": "Science Wing — Ground Floor Lobby",
                "faculty_contact_hint": "",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team photo standing beside the Red Ribbon marker in the Science Wing lobby.",
                "base_points": 600,
                "min_points": 150,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": c3,
                "track_id": track_a_id,
                "order_index": 3,
                "code_name": "CASE FILE #03",
                "title": "The Silent Witness",
                "briefing_text": "An eyewitness saw the killer fleeing the Grand Library with a stained velvet glove. They refuse to speak over radio — find our live Witness on campus and obtain their 4-digit Clearance PIN.",
                "revealed_clue_text": "Witness Testimony: \"I saw Dr. Julian Vance rushing out of the Grand Library holding a Poisoned Chalice! He dropped a brass token engraved with part of the vault code: CRIMSON.\"",
                "location_hint": "Faculty Lounge / Society Desk (Check with Witness)",
                "faculty_contact_hint": "Ask the designated Faculty Member or Society Organizer wearing the Red Lanyard for today's Witness PIN.",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team selfie WITH the Faculty Member / Organizer Witness to confirm your interrogation!",
                "base_points": 700,
                "min_points": 200,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": c4,
                "track_id": track_a_id,
                "order_index": 4,
                "code_name": "CASE FILE #04",
                "title": "The Vault of Motives",
                "briefing_text": "Every clue connects: the Poisoned Chalice, the Grand Library, and Dr. Julian Vance. Crack the final numeric lock found at the Library entrance to retrieve the last digit of the master code.",
                "revealed_clue_text": "Vault Opened! Inside lies Lord Blackwood's will — Dr. Julian Vance was about to be cut out of the estate. The final piece of the master seal is '-7', making the full code: CRIMSON-7. Head to Final Accusation!",
                "location_hint": "Library Entrance — Reading Hall Archway",
                "faculty_contact_hint": "",
                "requires_photo_proof": False,
                "photo_prompt": "No photo required for the final vault — proceed directly to the Final Accusation!",
                "base_points": 800,
                "min_points": 250,
                "decay_per_min": 5,
                "created_at": now,
            },
            # --- TRACK B: SHADOW TRAIL (Different campus locations, same Final Accusation) ---
            {
                "id": b1,
                "track_id": track_b_id,
                "order_index": 1,
                "code_name": "SHADOW FILE #01",
                "title": "The Backstage Note",
                "briefing_text": "Before collapsing at the gala, Lord Blackwood met someone secretly behind the Main Auditorium stage. Pass the campus trivia check to unlock the backstage security log.",
                "revealed_clue_text": "Security log shows a doctor carrying a silver chalice heading toward the Grand Library. Find the gold envelope marked #B1 at the Main Auditorium entrance.",
                "location_hint": "Main Auditorium — Front Entrance Pillars",
                "faculty_contact_hint": "",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team selfie holding the Gold Envelope #B1 at the Main Auditorium entrance.",
                "base_points": 500,
                "min_points": 150,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": b2,
                "track_id": track_b_id,
                "order_index": 2,
                "code_name": "SHADOW FILE #02",
                "title": "The Cafeteria Cipher",
                "briefing_text": "A waiter overheard the suspect discussing famous artists and performers at the Cafeteria Patio. Identify the correct faces to unlock the waiter's statement.",
                "revealed_clue_text": "The waiter remembers the suspect's surname: 'Vance' — a physician who argued with Lord Blackwood! Head to the Cafeteria Patio noticeboard and find the gold ribbon.",
                "location_hint": "Cafeteria Patio — Outdoor Seating Noticeboard",
                "faculty_contact_hint": "",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team selfie next to the Gold Ribbon marker at the Cafeteria Patio.",
                "base_points": 600,
                "min_points": 150,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": b3,
                "track_id": track_b_id,
                "order_index": 3,
                "code_name": "SHADOW FILE #03",
                "title": "The Admin Block Informant",
                "briefing_text": "An informant near the Admin Block saw Dr. Julian Vance hiding something after the gala. Meet Witness #2 on campus to get their 4-digit Clearance PIN.",
                "revealed_clue_text": "Informant Testimony: \"Dr. Julian Vance used a Poisoned Chalice inside the Grand Library! He dropped a tag stamped with the first half of the master code: CRIMSON.\"",
                "location_hint": "Admin Block — Ground Floor Corridor",
                "faculty_contact_hint": "Find the Faculty Member or Organizer wearing the Gold/Yellow Lanyard for Witness #2's PIN.",
                "requires_photo_proof": True,
                "photo_prompt": "Upload a team selfie WITH Witness #2 (Admin Block Organizer/Faculty)!",
                "base_points": 700,
                "min_points": 200,
                "decay_per_min": 5,
                "created_at": now,
            },
            {
                "id": b4,
                "track_id": track_b_id,
                "order_index": 4,
                "code_name": "SHADOW FILE #04",
                "title": "The Clock Tower Seal",
                "briefing_text": "All trails converge! Unlock the final locker tag near the Clock Tower to recover the last digit of the Master Seal Code.",
                "revealed_clue_text": "Seal Broken! The final piece of the master code is '-7' (full code: CRIMSON-7). You have all the proof: Dr. Julian Vance, Poisoned Chalice, Grand Library. Submit your Final Accusation!",
                "location_hint": "Clock Tower — Central Lawn Bench",
                "faculty_contact_hint": "",
                "requires_photo_proof": False,
                "photo_prompt": "No photo needed — proceed directly to the Final Accusation!",
                "base_points": 800,
                "min_points": 250,
                "decay_per_min": 5,
                "created_at": now,
            },
        ]
        for c in seed_clues:
            self.clues[c["id"]] = c

        self.minigames[c1] = {
            "id": str(uuid.uuid4()),
            "clue_id": c1,
            "type": "trivia",
            "title": "General Knowledge Clearance",
            "instructions": "Answer at least 2 out of 3 general knowledge questions correctly to unseal the toxicology dossier.",
            "config": {
                "pass_score": 2,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which planet in our solar system is known as the 'Red Planet'?",
                        "options": ["Venus", "Mars", "Jupiter", "Saturn"],
                        "correct_index": 1,
                    },
                    {
                        "id": "q2",
                        "question": "What does 'HTTP' stand for on the internet?",
                        "options": [
                            "High Tech Transfer Protocol",
                            "Hyperlink Text Tracking Program",
                            "HyperText Transfer Protocol",
                            "Host Terminal Transport Path",
                        ],
                        "correct_index": 2,
                    },
                    {
                        "id": "q3",
                        "question": "In which city is the Eiffel Tower located?",
                        "options": ["Paris", "London", "Rome", "Berlin"],
                        "correct_index": 0,
                    },
                ],
            },
        }
        self.minigames[c2] = {
            "id": str(uuid.uuid4()),
            "clue_id": c2,
            "type": "photo_match",
            "title": "Portrait Lineup Identification",
            "instructions": "Select BOTH Nobel Prize–winning scientists from the suspect gallery below to decode the diary.",
            "config": {
                "prompt": "Select the 2 Nobel Prize-winning physicists/chemists from the gallery:",
                "items": [
                    {
                        "id": "p1",
                        "name": "Albert Einstein",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg",
                        "is_correct": True,
                    },
                    {
                        "id": "p2",
                        "name": "Charlie Chaplin",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg",
                        "is_correct": False,
                    },
                    {
                        "id": "p3",
                        "name": "Nikola Tesla",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg",
                        "is_correct": True,
                    },
                    {
                        "id": "p4",
                        "name": "Wolfgang Mozart",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg",
                        "is_correct": False,
                    },
                ],
            },
        }
        self.minigames[c3] = {
            "id": str(uuid.uuid4()),
            "clue_id": c3,
            "type": "pin_code",
            "title": "Witness Clearance PIN",
            "instructions": "Meet the live campus witness (Faculty Member or Society Organizer) and enter the secret PIN they give you.",
            "config": {
                "prompt": "Enter the 4-digit Witness Clearance PIN:",
                "secret_pin": "4829",
                "hint": "Locate the society organizer or faculty witness wearing the Red Lanyard.",
            },
        }
        self.minigames[c4] = {
            "id": str(uuid.uuid4()),
            "clue_id": c4,
            "type": "pin_code",
            "title": "The Blackwood Vault Lock",
            "instructions": "Count the letters in the victim's surname (BLACKWOOD) and append the number of clues in this case (4).",
            "config": {
                "prompt": "Enter the Vault Lock Code:",
                "secret_pin": "94",
                "hint": "BLACKWOOD has 9 letters + 4 case files.",
            },
        }
        # Track B Minigames
        self.minigames[b1] = {
            "id": str(uuid.uuid4()),
            "clue_id": b1,
            "type": "trivia",
            "title": "Campus General Knowledge Check",
            "instructions": "Answer at least 2 out of 3 general knowledge questions correctly to unlock the security log.",
            "config": {
                "pass_score": 2,
                "questions": [
                    {
                        "id": "bq1",
                        "question": "Which country is home to the Great Wall?",
                        "options": ["Japan", "China", "Thailand", "South Korea"],
                        "correct_index": 1,
                    },
                    {
                        "id": "bq2",
                        "question": "How many continents are there on Earth?",
                        "options": ["5", "6", "7", "8"],
                        "correct_index": 2,
                    },
                    {
                        "id": "bq3",
                        "question": "Which gas do plants absorb from the atmosphere during photosynthesis?",
                        "options": ["Carbon Dioxide", "Oxygen", "Nitrogen", "Helium"],
                        "correct_index": 0,
                    },
                ],
            },
        }
        self.minigames[b2] = {
            "id": str(uuid.uuid4()),
            "clue_id": b2,
            "type": "photo_match",
            "title": "Iconic Arts & Cinema Lineup",
            "instructions": "Select BOTH famous figures from Cinema & Music below.",
            "config": {
                "prompt": "Select the 2 icons of Cinema & Music from the portraits below:",
                "items": [
                    {
                        "id": "bp1",
                        "name": "Charlie Chaplin",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg",
                        "is_correct": True,
                    },
                    {
                        "id": "bp2",
                        "name": "Albert Einstein",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg",
                        "is_correct": False,
                    },
                    {
                        "id": "bp3",
                        "name": "Wolfgang Mozart",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg",
                        "is_correct": True,
                    },
                    {
                        "id": "bp4",
                        "name": "Nikola Tesla",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg",
                        "is_correct": False,
                    },
                ],
            },
        }
        self.minigames[b3] = {
            "id": str(uuid.uuid4()),
            "clue_id": b3,
            "type": "pin_code",
            "title": "Informant Clearance PIN",
            "instructions": "Meet Witness #2 near the Admin Block and enter the 4-digit PIN they give you.",
            "config": {
                "prompt": "Enter Witness #2 Clearance PIN:",
                "secret_pin": "7315",
                "hint": "Look for the society organizer or faculty witness wearing the Gold/Yellow Lanyard.",
            },
        }
        self.minigames[b4] = {
            "id": str(uuid.uuid4()),
            "clue_id": b4,
            "type": "pin_code",
            "title": "Clock Tower Cipher",
            "instructions": "Count the letters in SHADOW (6) and append the number of clues in your trail (4).",
            "config": {
                "prompt": "Enter the Clock Tower Code:",
                "secret_pin": "64",
                "hint": "SHADOW (6 letters) + 4 clues = 64.",
            },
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
