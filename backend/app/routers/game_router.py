from datetime import datetime, timedelta, timezone
from typing import Any
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.auth import get_current_user_payload, require_team
from app.database import get_repo, utc_now_iso
from app.question_bank import generate_gate_questions
from app.schemas import FinalAccusationRequest, GateSubmitRequest, MinigameSubmitRequest
from app.scoring import (
    calculate_time_based_points,
    evaluate_minigame,
    first_finder_bonus,
    parse_iso_dt,
    sanitize_minigame_for_team,
)
from app.security import rate_limit, validate_image_upload

router = APIRouter(prefix="/api/game", tags=["game"])


def _is_game_open_for_team(cfg: dict[str, Any], team: dict[str, Any]) -> bool:
    return bool(cfg.get("is_active", False) or team.get("game_unlocked", False))


def _ensure_active_team(repo, team_id: str) -> dict[str, Any]:
    team = repo.get_user_by_id(team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found.")
    if team.get("is_eliminated"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your team has been eliminated from the investigation.",
        )
    cfg = repo.get_event_settings()
    if not _is_game_open_for_team(cfg, team):
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Cases are currently closed. Please wait for the organizers to unlock the game.",
        )
    return team


def _unlock_next_clue_if_any(repo, team_id: str, completed_clue_id: str, track_id: str | None = None) -> str | None:
    clues = repo.list_clues(track_id=track_id)
    for idx, c in enumerate(clues):
        if c["id"] == completed_clue_id and idx + 1 < len(clues):
            next_clue = clues[idx + 1]
            if not repo.get_progress(team_id, next_clue["id"]):
                repo.upsert_progress(team_id, next_clue["id"], {"unlocked_at": utc_now_iso()})
            return next_clue["id"]
    return None


def _build_final_twist_payload(cfg: dict[str, Any]) -> dict[str, Any]:
    """Server-side final reveal returned ONLY after a team solves the Final Accusation."""
    return {
        "headline": "CASE SOLVED — BUT YOU WERE PLAYED",
        "paragraphs": [
            f"You accused the {cfg['final_suspect']}. You identified {cfg['final_weapon']}. You pinpointed {cfg['final_location']}. You cracked {cfg['final_secret_code']}. Every single answer matches the dossier — yet the Professor never died from the tea.",
            f"The mug held coloured water. The Professor was manipulated into staging a false collapse so every squad would chase the wrong victim while the real crime unfolded in plain sight.",
        ],
        "mastermind": "The real victim is the Faculty Witness — and the Officer pulled the strings across every route.",
        "victory_phrase": "THE LAST SIP WAS CRIMSON-7.",
    }


@router.get("/caseboard")
def get_caseboard(payload: dict[str, Any] = Depends(require_team)):
    repo = get_repo()
    team_id = payload["sub"]
    team = repo.get_user_by_id(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")

    track_id = team.get("track_id")
    if not track_id:
        track_id = repo.pick_next_round_robin_track_id()
        if track_id:
            team = repo.update_user(team_id, {"track_id": track_id}) or team

    track = repo.get_track(track_id) if track_id else None
    cfg = repo.get_event_settings()
    clues = repo.list_clues(track_id=track_id)
    cases_locked = not _is_game_open_for_team(cfg, team)

    if cases_locked:
        return {
            "event": {
                "event_title": cfg["event_title"],
                "event_subtitle": cfg["event_subtitle"],
                "is_active": cfg["is_active"],
                "final_bonus_points": cfg["final_bonus_points"],
            },
            "team": {
                "id": team["id"],
                "username": team["username"],
                "team_name": team["team_name"],
                "members": team.get("members", ""),
                "track_id": track_id,
                "track_name": track["name"] if track else None,
                "game_unlocked": team.get("game_unlocked", False),
                "total_points": team["total_points"],
                "is_eliminated": team["is_eliminated"],
            },
            "track": track,
            "cases_locked": True,
            "clues": [],
            "completed_count": 0,
            "total_clues": len(clues),
            "final_unlocked": False,
            "has_solved_final": False,
            "accusations": [],
        }

    # Ensure first clue of this track is unlocked if clues exist
    if clues and not repo.get_progress(team_id, clues[0]["id"]):
        repo.upsert_progress(team_id, clues[0]["id"], {"unlocked_at": utc_now_iso()})

    progress_list = repo.get_team_progress_list(team_id)
    progress_by_clue = {p["clue_id"]: p for p in progress_list}
    now_dt = datetime.now(timezone.utc)

    case_files = []
    completed_count = 0
    collected_fragments: list[str] = []

    for clue in clues:
        prog = progress_by_clue.get(clue["id"])
        latest_photo = repo.get_latest_photo_submission(team_id, clue["id"])

        if not prog:
            clue_status = "locked"
        elif prog.get("completed_at"):
            clue_status = "completed"
            completed_count += 1
        elif prog.get("minigame_solved_at"):
            if clue.get("requires_photo_proof", True):
                if latest_photo and latest_photo["status"] == "pending":
                    clue_status = "pending_review"
                elif latest_photo and latest_photo["status"] == "rejected":
                    clue_status = "rejected"
                else:
                    clue_status = "awaiting_photo"
            else:
                clue_status = "completed"
                completed_count += 1
        else:
            clue_status = "active"

        is_unlocked = clue_status != "locked"
        is_minigame_solved = bool(prog and prog.get("minigame_solved_at"))
        gate_passed = bool(
            prog and (prog.get("gate_passed_at") or prog.get("minigame_solved_at") or prog.get("completed_at"))
        )
        gate_locked_until = prog.get("gate_locked_until") if (prog and not gate_passed) else None
        gate_questions_safe = []
        if is_unlocked and not gate_passed:
            for gq in generate_gate_questions(clue["id"], team_id):
                gate_questions_safe.append(
                    {
                        "id": gq["id"],
                        "kind": gq["kind"],
                        "question": gq["question"],
                        "image_url": gq["image_url"],
                        "options": gq["options"],
                    }
                )

        elapsed_sec = 0
        if prog and prog.get("unlocked_at"):
            elapsed_sec = max(0, int((now_dt - parse_iso_dt(prog["unlocked_at"])).total_seconds()))

        raw_h1 = clue.get("hint_1") or ""
        raw_h2 = clue.get("hint_2") or ""
        h1_unlocked = gate_passed and bool(raw_h1) and is_unlocked and (clue_status == "completed" or elapsed_sec >= 180)
        h2_unlocked = gate_passed and bool(raw_h2) and is_unlocked and (clue_status == "completed" or elapsed_sec >= 360)

        frag = clue.get("evidence_fragment") or ""
        revealed_fragment = frag if (clue_status == "completed" and frag) else None
        if revealed_fragment:
            collected_fragments.append(revealed_fragment)

        case_files.append(
            {
                "id": clue["id"],
                "order_index": clue["order_index"],
                "code_name": clue["code_name"],
                "title": clue["title"] if is_unlocked else "CLASSIFIED CASE FILE",
                "status": clue_status,
                "gate_passed": gate_passed if is_unlocked else False,
                "gate_locked_until": gate_locked_until,
                "gate_penalty_seconds": int(cfg.get("gate_penalty_seconds", 5)),
                "gate_questions": gate_questions_safe,
                "briefing_text": (
                    clue["briefing_text"]
                    if (is_unlocked and gate_passed)
                    else (
                        "Pass the 2-question General Knowledge clearance check to open this case file."
                        if is_unlocked
                        else "Solve the preceding case file to unseal this dossier."
                    )
                ),
                "revealed_clue_text": clue["revealed_clue_text"] if is_minigame_solved else None,
                "location_hint": clue["location_hint"] if is_minigame_solved else None,
                "faculty_contact_hint": clue.get("faculty_contact_hint", "") if (is_unlocked and gate_passed) else "",
                "hint_1": raw_h1 if h1_unlocked else None,
                "hint_2": raw_h2 if h2_unlocked else None,
                "has_hint_1": bool(raw_h1) and gate_passed,
                "has_hint_2": bool(raw_h2) and gate_passed,
                "hint_1_in_sec": max(0, 180 - elapsed_sec) if (is_unlocked and gate_passed and raw_h1 and not h1_unlocked) else 0,
                "hint_2_in_sec": max(0, 360 - elapsed_sec) if (is_unlocked and gate_passed and raw_h2 and not h2_unlocked) else 0,
                "evidence_fragment": revealed_fragment,
                "requires_photo_proof": clue.get("requires_photo_proof", True),
                "photo_prompt": clue.get("photo_prompt", ""),
                "base_points": clue["base_points"],
                "min_points": clue["min_points"],
                "decay_per_min": clue["decay_per_min"],
                "unlocked_at": prog["unlocked_at"] if prog else None,
                "minigame_solved_at": prog["minigame_solved_at"] if prog else None,
                "completed_at": prog["completed_at"] if prog else None,
                "points_awarded": prog["points_awarded"] if prog else 0,
                "minigame": sanitize_minigame_for_team(clue["minigame"]) if (is_unlocked and gate_passed and clue.get("minigame")) else None,
                "latest_photo": latest_photo if is_unlocked else None,
            }
        )

    accusations = repo.get_team_accusations(team_id)
    has_solved_final = any(a.get("is_correct") for a in accusations)
    final_unlocked = len(clues) > 0 and completed_count == len(clues)

    all_evidence_fragments: list[dict[str, str]] = []
    final_convergence_clue: str | None = None
    suspect_profiles: list[dict[str, str]] = []
    if final_unlocked:
        tracks_by_id = {tr["id"]: tr for tr in repo.list_tracks()}
        for c in repo.list_clues():
            frag_txt = (c.get("evidence_fragment") or "").strip()
            if frag_txt:
                tr_obj = tracks_by_id.get(c.get("track_id"))
                all_evidence_fragments.append(
                    {
                        "route": tr_obj["name"] if tr_obj else "Route",
                        "fragment": frag_txt,
                    }
                )
        final_convergence_clue = (
            "All 5 routes converge at CPED Backside. Compare the 5 Evidence Fragments and the Suspect Profiles below "
            "to deduce who staged the Professor's collapse, what the real murder weapon is, where the crime happens, "
            "and the folder code from the opening briefing."
        )
        suspect_profiles = [
            {
                "name": "Professor",
                "details": "Collapsed in the Main Lobby at 11:00 PM holding a red cup; entered the Admin Office at 10:45 PM with folder CRIMSON-7.",
            },
            {
                "name": "Officer",
                "details": "Investigating officer in uniform who sent every clue message; carries a green pen and holds the Admin Office master key.",
            },
            {
                "name": "Faculty Witness",
                "details": "Scheduled to testify at 3:00 PM at CPED Backside; received a thermos of 'calming tea' at 2:15 PM.",
            },
            {
                "name": "Lab Technician",
                "details": "Maintains DS Lab and ES Lab equipment; has no uniform and no master key to the Admin Office.",
            },
        ]

    return {
        "event": {
            "event_title": cfg["event_title"],
            "event_subtitle": cfg["event_subtitle"],
            "is_active": cfg["is_active"],
            "final_bonus_points": cfg["final_bonus_points"],
        },
        "team": {
            "id": team["id"],
            "username": team["username"],
            "team_name": team["team_name"],
            "members": team.get("members", ""),
            "track_id": track_id,
            "track_name": track["name"] if track else None,
            "track_color": track["color"] if track else "#C81D25",
            "game_unlocked": team.get("game_unlocked", False),
            "total_points": team["total_points"],
            "is_eliminated": team["is_eliminated"],
        },
        "track": track,
        "cases_locked": False,
        "clues": case_files,
        "collected_fragments": collected_fragments,
        "all_evidence_fragments": all_evidence_fragments,
        "final_convergence_clue": final_convergence_clue,
        "suspect_profiles": suspect_profiles,
        "completed_count": completed_count,
        "total_clues": len(clues),
        "final_unlocked": final_unlocked,
        "has_solved_final": has_solved_final,
        "final_twist": _build_final_twist_payload(cfg) if has_solved_final else None,
        "accusations": accusations,
    }


@router.post(
    "/clues/{clue_id}/submit-gate",
    dependencies=[Depends(rate_limit("gate", max_requests=40, window_seconds=60))],
)
def submit_gate(
    clue_id: str,
    req: GateSubmitRequest,
    payload: dict[str, Any] = Depends(require_team),
):
    repo = get_repo()
    team_id = payload["sub"]
    team = _ensure_active_team(repo, team_id)

    clue = repo.get_clue(clue_id)
    if not clue:
        raise HTTPException(status_code=404, detail="Clue not found.")
    if team.get("track_id") and clue.get("track_id") and clue["track_id"] != team["track_id"]:
        raise HTTPException(status_code=403, detail="Access denied: this clue belongs to another track.")

    prog = repo.get_progress(team_id, clue_id)
    if not prog:
        raise HTTPException(status_code=403, detail="This clue is still locked.")

    if prog.get("gate_passed_at") or prog.get("minigame_solved_at"):
        return {"passed": True, "message": "Clearance already granted."}

    now_dt = datetime.now(timezone.utc)
    locked_until = prog.get("gate_locked_until")
    if locked_until:
        lock_dt = parse_iso_dt(locked_until)
        if now_dt < lock_dt:
            remaining = max(1, int((lock_dt - now_dt).total_seconds()) + 1)
            return {
                "passed": False,
                "penalty_seconds": remaining,
                "gate_locked_until": locked_until,
                "message": f"Cooldown active! Wait {remaining}s before retrying.",
            }

    questions = generate_gate_questions(clue_id, team_id)
    all_correct = all(
        str(q["id"]) in req.answers and int(req.answers[str(q["id"])]) == int(q["correct_index"])
        for q in questions
    )

    if all_correct:
        repo.upsert_progress(
            team_id,
            clue_id,
            {"gate_passed_at": now_dt.isoformat(), "gate_locked_until": None},
        )
        return {"passed": True, "message": "Clearance granted! Case file unsealed."}

    cfg = repo.get_event_settings()
    penalty = max(0, int(cfg.get("gate_penalty_seconds", 5)))
    until_iso = (now_dt + timedelta(seconds=penalty)).isoformat()
    repo.upsert_progress(team_id, clue_id, {"gate_locked_until": until_iso})
    return {
        "passed": False,
        "penalty_seconds": penalty,
        "gate_locked_until": until_iso,
        "message": f"Wrong answer! {penalty}-second penalty before next attempt.",
    }


@router.post(
    "/clues/{clue_id}/submit-minigame",
    dependencies=[Depends(rate_limit("minigame", max_requests=30, window_seconds=60))],
)
def submit_minigame(
    clue_id: str,
    req: MinigameSubmitRequest,
    payload: dict[str, Any] = Depends(require_team),
):
    repo = get_repo()
    team_id = payload["sub"]
    team = _ensure_active_team(repo, team_id)

    clue = repo.get_clue(clue_id)
    if not clue:
        raise HTTPException(status_code=404, detail="Clue not found.")

    # IDOR / BOLA check: ensure clue belongs to the team's assigned track
    if team.get("track_id") and clue.get("track_id") and clue["track_id"] != team["track_id"]:
        raise HTTPException(status_code=403, detail="Access denied: this clue belongs to another track.")

    prog = repo.get_progress(team_id, clue_id)
    if not prog:
        raise HTTPException(status_code=403, detail="This clue is still locked.")

    if not (prog.get("gate_passed_at") or prog.get("minigame_solved_at")):
        raise HTTPException(
            status_code=403,
            detail="Complete the 2-question General Knowledge clearance check first.",
        )

    if prog.get("minigame_solved_at"):
        return {
            "passed": True,
            "message": "Minigame already solved for this clue.",
            "revealed_clue_text": clue["revealed_clue_text"],
            "location_hint": clue["location_hint"],
            "points_awarded": prog.get("points_awarded", 0),
        }

    mg = clue.get("minigame")
    if not mg:
        raise HTTPException(status_code=400, detail="No minigame configured for this clue.")

    passed, message, details = evaluate_minigame(mg["type"], mg["config"], req.model_dump())
    if not passed:
        return {"passed": False, "message": message, "details": details}

    now_iso = utc_now_iso()
    updates: dict[str, Any] = {"minigame_solved_at": now_iso}
    points_awarded = 0
    next_clue_id = None

    # If no photo proof is required, award speed points + first-finder bonus and unlock next clue right away
    if not clue.get("requires_photo_proof", True):
        prior_completions = repo.count_clue_order_completions(clue["order_index"], exclude_team_id=team_id)
        base_earned, _ = calculate_time_based_points(
            unlocked_at=prog["unlocked_at"],
            completed_at=now_iso,
            base_points=clue["base_points"],
            min_points=clue["min_points"],
            decay_per_min=clue["decay_per_min"],
        )
        points_awarded = base_earned + first_finder_bonus(prior_completions)
        updates["completed_at"] = now_iso
        updates["points_awarded"] = points_awarded
        repo.update_user(
            team_id,
            {
                "total_points": team["total_points"] + points_awarded,
                "last_scored_at": now_iso,
            },
        )
        next_clue_id = _unlock_next_clue_if_any(repo, team_id, clue_id, track_id=team.get("track_id"))

    repo.upsert_progress(team_id, clue_id, updates)

    return {
        "passed": True,
        "message": message,
        "details": details,
        "revealed_clue_text": clue["revealed_clue_text"],
        "location_hint": clue["location_hint"],
        "requires_photo_proof": clue.get("requires_photo_proof", True),
        "points_awarded": points_awarded,
        "next_clue_id": next_clue_id,
    }


@router.post(
    "/clues/{clue_id}/upload-photo",
    dependencies=[Depends(rate_limit("upload_photo", max_requests=12, window_seconds=60))],
)
async def upload_photo_proof(
    clue_id: str,
    file: UploadFile = File(...),
    caption: str = Form(default=""),
    payload: dict[str, Any] = Depends(require_team),
):
    repo = get_repo()
    team_id = payload["sub"]
    team = _ensure_active_team(repo, team_id)

    clue = repo.get_clue(clue_id)
    if not clue:
        raise HTTPException(status_code=404, detail="Clue not found.")

    # IDOR / BOLA check: ensure clue belongs to the team's assigned track
    if team.get("track_id") and clue.get("track_id") and clue["track_id"] != team["track_id"]:
        raise HTTPException(status_code=403, detail="Access denied: this clue belongs to another track.")

    prog = repo.get_progress(team_id, clue_id)
    if not prog or not prog.get("minigame_solved_at"):
        raise HTTPException(status_code=400, detail="Solve the clue's minigame before uploading photo proof.")

    if prog.get("completed_at"):
        raise HTTPException(status_code=400, detail="This clue is already verified and completed.")

    latest = repo.get_latest_photo_submission(team_id, clue_id)
    if latest and latest["status"] == "pending":
        raise HTTPException(
            status_code=409,
            detail="You already have a photo pending admin review for this clue.",
        )

    content = await file.read()
    safe_mime = validate_image_upload(content, file.content_type)

    image_url = repo.upload_image("clue-proofs", file.filename or "proof.jpg", content, safe_mime)
    submission = repo.create_photo_submission(
        {
            "team_id": team_id,
            "clue_id": clue_id,
            "image_url": image_url,
            "caption": caption.strip(),
        }
    )

    return {
        "message": "Evidence photo transmitted! Awaiting manual verification by an Admin.",
        "submission": submission,
    }


@router.post(
    "/final-accusation",
    dependencies=[Depends(rate_limit("final_accusation", max_requests=10, window_seconds=60))],
)
def submit_final_accusation(
    req: FinalAccusationRequest,
    payload: dict[str, Any] = Depends(require_team),
):
    repo = get_repo()
    team_id = payload["sub"]
    team = _ensure_active_team(repo, team_id)

    clues = repo.list_clues(track_id=team.get("track_id"))
    clue_ids = {c["id"] for c in clues}
    progress_list = repo.get_team_progress_list(team_id)
    completed_ids = {p["clue_id"] for p in progress_list if p.get("completed_at") and p["clue_id"] in clue_ids}
    if not clues or len(completed_ids) < len(clues):
        raise HTTPException(
            status_code=403,
            detail="You must complete and verify all case files before making the Final Accusation.",
        )

    existing = repo.get_team_accusations(team_id)
    if any(a.get("is_correct") for a in existing):
        raise HTTPException(status_code=400, detail="Your team has already cracked the case!")

    cfg = repo.get_event_settings()
    norm = lambda v: " ".join(str(v).strip().lower().split())

    configured_suspect = norm(cfg["final_suspect"])
    accepted_suspects = {configured_suspect}
    if configured_suspect == "officer":
        accepted_suspects.update({"the officer"})
    suspect_ok = norm(req.suspect) in accepted_suspects

    configured_weapon = norm(cfg["final_weapon"])
    accepted_weapons = {configured_weapon}
    if configured_weapon == "poisoned tea in a thermos":
        accepted_weapons.update(
            {
                "poisoned tea",
                "thermos",
                "thermos of poisoned tea",
                "tea in a thermos",
                "poison tea",
                "poison tea in a thermos",
                "poisoned calming tea",
                "calming tea",
                "calming tea in a thermos",
                "poisoned tea thermos",
                "poisoned drink in a thermos",
                "tea",
            }
        )
    weapon_ok = norm(req.weapon) in accepted_weapons

    configured_location = norm(cfg["final_location"])
    accepted_locations = {configured_location}
    if configured_location == "cped backside":
        accepted_locations.update({"cped", "backside of cped", "cped back"})
    location_ok = norm(req.location) in accepted_locations

    expected_code = norm(cfg.get("final_secret_code", ""))
    accepted_codes = {expected_code}
    if expected_code == "crimson-7":
        accepted_codes.update({"crimson 7", "crimson7"})
    code_ok = (not expected_code) or (norm(req.secret_code) in accepted_codes)

    is_correct = suspect_ok and weapon_ok and location_ok and code_ok
    points_awarded = int(cfg.get("final_bonus_points", 1000)) if is_correct else 0

    record = repo.create_final_accusation(
        {
            "team_id": team_id,
            "suspect": req.suspect.strip(),
            "weapon": req.weapon.strip(),
            "location": req.location.strip(),
            "secret_code": req.secret_code.strip(),
            "is_correct": is_correct,
            "points_awarded": points_awarded,
        }
    )

    if is_correct:
        repo.update_user(
            team_id,
            {
                "total_points": team["total_points"] + points_awarded,
                "last_scored_at": utc_now_iso(),
            },
        )

    return {
        "is_correct": is_correct,
        "field_results": {
            "suspect": suspect_ok,
            "weapon": weapon_ok,
            "location": location_ok,
            "secret_code": code_ok,
        },
        "points_awarded": points_awarded,
        "message": (
            f"CASE SOLVED! You earned +{points_awarded} bonus points!"
            if is_correct
            else "Your deduction doesn't match all the evidence. Review your unlocked case files and try again."
        ),
        "final_twist": _build_final_twist_payload(cfg) if is_correct else None,
        "accusation": record,
    }


@router.get("/leaderboard")
def get_leaderboard(payload: dict[str, Any] = Depends(get_current_user_payload)):
    repo = get_repo()
    viewer_id = payload.get("sub")
    is_admin = payload.get("role") == "admin"
    teams = repo.list_teams()
    tracks_by_id = {tr["id"]: tr for tr in repo.list_tracks()}
    all_clues = repo.list_clues()
    clue_ids_by_track: dict[str | None, set[str]] = {}
    for c in all_clues:
        clue_ids_by_track.setdefault(c.get("track_id"), set()).add(c["id"])

    rows = []
    for idx, t in enumerate(teams, start=1):
        tid = t.get("track_id")
        track_clue_ids = clue_ids_by_track.get(tid, set())
        track_obj = tracks_by_id.get(tid) if tid else None
        prog = repo.get_team_progress_list(t["id"])
        completed = sum(1 for p in prog if p.get("completed_at") and p["clue_id"] in track_clue_ids)
        accusations = repo.get_team_accusations(t["id"])
        solved_final = any(a.get("is_correct") for a in accusations)
        is_self = t["id"] == viewer_id
        # Strictly isolate private team fields (username, members, internal UUID) from other teams
        row: dict[str, Any] = {
            "rank": idx,
            "team_name": t["team_name"] or f"Squad #{idx}",
            "track_name": track_obj["name"] if track_obj else None,
            "track_color": track_obj["color"] if track_obj else "#D4A359",
            "total_points": t["total_points"],
            "completed_clues": completed,
            "total_clues": len(track_clue_ids),
            "solved_final": solved_final,
            "is_eliminated": t["is_eliminated"],
            "is_self": is_self,
        }
        if is_admin or is_self:
            row["team_id"] = t["id"]
            row["username"] = t["username"]
            row["members"] = t.get("members", "")
        rows.append(row)
    return {"leaderboard": rows}


@router.get("/squads")
def get_all_squads(payload: dict[str, Any] = Depends(get_current_user_payload)):
    """Public-safe directory of all squads participating in the hunt."""
    repo = get_repo()
    viewer_id = payload.get("sub")
    teams = repo.list_teams()
    tracks_by_id = {tr["id"]: tr for tr in repo.list_tracks()}
    all_clues = repo.list_clues()
    clue_ids_by_track: dict[str | None, set[str]] = {}
    for c in all_clues:
        clue_ids_by_track.setdefault(c.get("track_id"), set()).add(c["id"])

    squads = []
    for idx, t in enumerate(teams, start=1):
        tid = t.get("track_id")
        track_clue_ids = clue_ids_by_track.get(tid, set())
        track_obj = tracks_by_id.get(tid) if tid else None
        prog = repo.get_team_progress_list(t["id"])
        completed = sum(1 for p in prog if p.get("completed_at") and p["clue_id"] in track_clue_ids)
        accusations = repo.get_team_accusations(t["id"])
        solved_final = any(a.get("is_correct") for a in accusations)
        raw_members = (t.get("members") or "").strip()
        member_count = len([m for m in raw_members.split(",") if m.strip()]) if raw_members else 1
        is_self = t["id"] == viewer_id
        entry: dict[str, Any] = {
            "rank": idx,
            "team_name": t["team_name"] or f"Squad #{idx}",
            "track_name": track_obj["name"] if track_obj else None,
            "track_color": track_obj["color"] if track_obj else "#C81D25",
            "total_points": t["total_points"],
            "completed_clues": completed,
            "total_clues": len(track_clue_ids),
            "solved_final": solved_final,
            "is_eliminated": t["is_eliminated"],
            "member_count": member_count,
            "is_self": is_self,
        }
        if is_self:
            entry["members"] = raw_members
        squads.append(entry)
    return {"squads": squads}
