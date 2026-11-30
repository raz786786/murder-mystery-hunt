import base64
import uuid
from datetime import datetime, timezone
from typing import Any

from app.auth import hash_password
from app.config import settings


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

        self.clues: dict[str, dict[str, Any]] = {}
        self.minigames: dict[str, dict[str, Any]] = {}  # keyed by clue_id
        self.team_progress: dict[tuple[str, str], dict[str, Any]] = {}  # (team_id, clue_id)
        self.photo_submissions: dict[str, dict[str, Any]] = {}
        self.final_accusations: list[dict[str, Any]] = []

        self._seed_clues()

    def _seed_clues(self) -> None:
        c1, c2, c3, c4 = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
        now = utc_now_iso()
        seed_clues = [
            {
                "id": c1,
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
        ]
        for c in seed_clues:
            self.clues[c["id"]] = c

        self.minigames[c1] = {
            "id": str(uuid.uuid4()),
            "clue_id": c1,
            "type": "trivia",
            "title": "Forensic Intelligence Check",
            "instructions": "Answer at least 2 out of 3 questions correctly to unseal the toxicology dossier.",
            "config": {
                "pass_score": 2,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which fictional detective famously resides at 221B Baker Street?",
                        "options": ["Hercule Poirot", "Sherlock Holmes", "Philip Marlowe", "Benoit Blanc"],
                        "correct_index": 1,
                    },
                    {
                        "id": "q2",
                        "question": "Which element has the chemical symbol Hg and was historically called quicksilver?",
                        "options": ["Arsenic", "Cyanide", "Mercury", "Lead"],
                        "correct_index": 2,
                    },
                    {
                        "id": "q3",
                        "question": "Who authored the classic murder mystery novel 'Murder on the Orient Express'?",
                        "options": ["Agatha Christie", "Arthur Conan Doyle", "Edgar Allan Poe", "Dan Brown"],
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
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d3/Albert_Einstein_Head.jpg/400px-Albert_Einstein_Head.jpg",
                        "is_correct": True,
                    },
                    {
                        "id": "p2",
                        "name": "William Shakespeare",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a2/Shakespeare.jpg/400px-Shakespeare.jpg",
                        "is_correct": False,
                    },
                    {
                        "id": "p3",
                        "name": "Marie Curie",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c8/Marie_Curie_c._1920s.jpg/400px-Marie_Curie_c._1920s.jpg",
                        "is_correct": True,
                    },
                    {
                        "id": "p4",
                        "name": "Leonardo da Vinci",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/Francesco_Melzi_-_Portrait_of_Leonardo.png/400px-Francesco_Melzi_-_Portrait_of_Leonardo.png",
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

    # --- Settings ---
    def get_event_settings(self) -> dict[str, Any]:
        return dict(self.event_settings)

    def update_event_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        self.event_settings.update({k: v for k, v in updates.items() if v is not None})
        self.event_settings["updated_at"] = utc_now_iso()
        return dict(self.event_settings)

    # --- Users ---
    def ensure_admin_exists(self) -> None:
        if not self.get_user_by_username(settings.ADMIN_USERNAME):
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

    # --- Clues & Minigames ---
    def list_clues(self) -> list[dict[str, Any]]:
        clues = sorted(self.clues.values(), key=lambda c: c["order_index"])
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
    """Production repository backed by Supabase PostgreSQL and Supabase Storage."""

    def __init__(self) -> None:
        from supabase import create_client

        self.client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)

    def ensure_admin_exists(self) -> None:
        if not self.get_user_by_username(settings.ADMIN_USERNAME):
            self.create_user(
                {
                    "username": settings.ADMIN_USERNAME,
                    "password_hash": hash_password(settings.ADMIN_PASSWORD),
                    "role": "admin",
                    "team_name": "Chief Investigator (Admin)",
                    "members": "Society Organizers",
                }
            )

    def get_event_settings(self) -> dict[str, Any]:
        res = self.client.table("event_settings").select("*").eq("id", 1).execute()
        if res.data:
            return res.data[0]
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
        ins = self.client.table("event_settings").insert(default_row).execute()
        return ins.data[0]

    def update_event_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        clean = {k: v for k, v in updates.items() if v is not None}
        clean["updated_at"] = utc_now_iso()
        res = self.client.table("event_settings").update(clean).eq("id", 1).execute()
        return res.data[0]

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        res = self.client.table("users").select("*").ilike("username", username.strip()).execute()
        return res.data[0] if res.data else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        res = self.client.table("users").select("*").eq("id", user_id).execute()
        return res.data[0] if res.data else None

    def create_user(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "username": data["username"].strip(),
            "password_hash": data["password_hash"],
            "role": data["role"],
            "team_name": data.get("team_name"),
            "members": data.get("members", ""),
        }
        res = self.client.table("users").insert(payload).execute()
        return res.data[0]

    def list_teams(self) -> list[dict[str, Any]]:
        res = self.client.table("users").select("*").eq("role", "team").execute()
        teams = res.data or []
        teams.sort(
            key=lambda t: (
                t.get("is_eliminated", False),
                -t.get("total_points", 0),
                t.get("last_scored_at") or "9999-12-31T00:00:00+00:00",
            )
        )
        return teams

    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        res = self.client.table("users").update(updates).eq("id", user_id).execute()
        return res.data[0] if res.data else None

    def list_clues(self) -> list[dict[str, Any]]:
        clues_res = self.client.table("clues").select("*").order("order_index").execute()
        mg_res = self.client.table("minigames").select("*").execute()
        mg_by_clue = {m["clue_id"]: m for m in (mg_res.data or [])}
        result = []
        for c in clues_res.data or []:
            c["minigame"] = mg_by_clue.get(c["id"])
            result.append(c)
        return result

    def get_clue(self, clue_id: str) -> dict[str, Any] | None:
        c_res = self.client.table("clues").select("*").eq("id", clue_id).execute()
        if not c_res.data:
            return None
        clue = c_res.data[0]
        mg_res = self.client.table("minigames").select("*").eq("clue_id", clue_id).execute()
        clue["minigame"] = mg_res.data[0] if mg_res.data else None
        return clue

    def create_clue_with_minigame(self, clue_data: dict[str, Any], minigame_data: dict[str, Any]) -> dict[str, Any]:
        c_res = self.client.table("clues").insert(clue_data).execute()
        clue = c_res.data[0]
        mg_payload = {**minigame_data, "clue_id": clue["id"]}
        mg_res = self.client.table("minigames").insert(mg_payload).execute()
        clue["minigame"] = mg_res.data[0]
        return clue

    def update_clue_with_minigame(
        self, clue_id: str, clue_updates: dict[str, Any], minigame_updates: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        clean_clue = {k: v for k, v in clue_updates.items() if v is not None}
        if clean_clue:
            self.client.table("clues").update(clean_clue).eq("id", clue_id).execute()
        if minigame_updates is not None:
            existing = self.client.table("minigames").select("id").eq("clue_id", clue_id).execute()
            if existing.data:
                self.client.table("minigames").update(minigame_updates).eq("clue_id", clue_id).execute()
            else:
                self.client.table("minigames").insert({**minigame_updates, "clue_id": clue_id}).execute()
        return self.get_clue(clue_id)

    def delete_clue(self, clue_id: str) -> bool:
        res = self.client.table("clues").delete().eq("id", clue_id).execute()
        return bool(res.data)

    def get_team_progress_list(self, team_id: str) -> list[dict[str, Any]]:
        res = self.client.table("team_progress").select("*").eq("team_id", team_id).execute()
        return res.data or []

    def get_progress(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        res = (
            self.client.table("team_progress")
            .select("*")
            .eq("team_id", team_id)
            .eq("clue_id", clue_id)
            .execute()
        )
        return res.data[0] if res.data else None

    def upsert_progress(self, team_id: str, clue_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_progress(team_id, clue_id)
        if existing:
            res = self.client.table("team_progress").update(updates).eq("id", existing["id"]).execute()
            return res.data[0]
        payload = {"team_id": team_id, "clue_id": clue_id, "unlocked_at": utc_now_iso(), **updates}
        res = self.client.table("team_progress").insert(payload).execute()
        return res.data[0]

    def create_photo_submission(self, data: dict[str, Any]) -> dict[str, Any]:
        res = self.client.table("photo_submissions").insert(data).execute()
        return res.data[0]

    def get_latest_photo_submission(self, team_id: str, clue_id: str) -> dict[str, Any] | None:
        res = (
            self.client.table("photo_submissions")
            .select("*")
            .eq("team_id", team_id)
            .eq("clue_id", clue_id)
            .order("submitted_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def list_photo_submissions(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        q = self.client.table("photo_submissions").select("*").order("submitted_at", desc=True)
        if status_filter:
            q = q.eq("status", status_filter)
        return q.execute().data or []

    def get_photo_submission(self, submission_id: str) -> dict[str, Any] | None:
        res = self.client.table("photo_submissions").select("*").eq("id", submission_id).execute()
        return res.data[0] if res.data else None

    def update_photo_submission(self, submission_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        res = self.client.table("photo_submissions").update(updates).eq("id", submission_id).execute()
        return res.data[0] if res.data else None

    def create_final_accusation(self, data: dict[str, Any]) -> dict[str, Any]:
        res = self.client.table("final_accusations").insert(data).execute()
        return res.data[0]

    def get_team_accusations(self, team_id: str) -> list[dict[str, Any]]:
        res = self.client.table("final_accusations").select("*").eq("team_id", team_id).execute()
        return res.data or []

    def list_final_accusations(self) -> list[dict[str, Any]]:
        res = self.client.table("final_accusations").select("*").order("submitted_at", desc=True).execute()
        return res.data or []

    def upload_image(self, bucket: str, filename: str, content: bytes, content_type: str) -> str:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
        path = f"{uuid.uuid4()}.{ext}"
        self.client.storage.from_(bucket).upload(
            path,
            content,
            file_options={"content-type": content_type or "image/jpeg", "upsert": "true"},
        )
        return self.client.storage.from_(bucket).get_public_url(path)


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
