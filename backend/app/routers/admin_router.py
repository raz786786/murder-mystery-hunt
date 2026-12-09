import uuid
from typing import Any
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.auth import require_admin
from app.database import get_repo, utc_now_iso
from app.question_bank import DEFAULT_PERSONALITIES_BANK, DEFAULT_TRIVIA_BANK
from app.schemas import (
    AssignTeamTrackRequest,
    BankPersonalityCreateRequest,
    BankTriviaCreateRequest,
    ClueCreateRequest,
    ClueUpdateRequest,
    EliminateTeamRequest,
    EventSettingsUpdateRequest,
    ReviewPhotoRequest,
    TeamGameLockRequest,
    TrackCloneRequest,
    TrackCreateRequest,
    TrackUpdateRequest,
)
from app.scoring import calculate_time_based_points, first_finder_bonus
from app.security import validate_external_image_url, validate_image_upload

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Session-extensible question & personality bank (pre-seeded with rich defaults)
_CUSTOM_TRIVIA_BANK: list[dict[str, Any]] = []
_CUSTOM_PERSONALITIES_BANK: list[dict[str, Any]] = []


@router.get("/overview")
def admin_overview(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    teams = repo.list_teams()
    clues = repo.list_clues()
    pending_photos = repo.list_photo_submissions(status_filter="pending")
    accusations = repo.list_final_accusations()
    cfg = repo.get_event_settings()

    return {
        "total_teams": len(teams),
        "active_teams": sum(1 for t in teams if not t["is_eliminated"]),
        "eliminated_teams": sum(1 for t in teams if t["is_eliminated"]),
        "total_clues": len(clues),
        "pending_reviews": len(pending_photos),
        "solved_cases": sum(1 for a in accusations if a.get("is_correct")),
        "settings": cfg,
    }


# ---------- Photo Review Queue ----------
@router.get("/submissions")
def list_submissions(
    status_filter: str | None = Query(default=None, alias="status"),
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    subs = repo.list_photo_submissions(status_filter=status_filter)
    clues_by_id = {c["id"]: c for c in repo.list_clues()}
    teams_by_id = {t["id"]: t for t in repo.list_teams()}

    enriched = []
    for s in subs:
        team = teams_by_id.get(s["team_id"], {})
        clue = clues_by_id.get(s["clue_id"], {})
        enriched.append(
            {
                **s,
                "team_name": team.get("team_name") or team.get("username", "Unknown Team"),
                "team_members": team.get("members", ""),
                "clue_code_name": clue.get("code_name", ""),
                "clue_title": clue.get("title", "Unknown Clue"),
                "clue_order_index": clue.get("order_index", 0),
                "clue_photo_prompt": clue.get("photo_prompt", ""),
                "clue_location_hint": clue.get("location_hint", ""),
            }
        )
    return {"submissions": enriched}


@router.post("/submissions/{submission_id}/review")
def review_submission(
    submission_id: str,
    req: ReviewPhotoRequest,
    admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    sub = repo.get_photo_submission(submission_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Photo submission not found.")
    if sub["status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Submission already reviewed ({sub['status']}).")

    now_iso = utc_now_iso()
    updated_sub = repo.update_photo_submission(
        submission_id,
        {
            "status": req.decision,
            "admin_note": req.admin_note.strip(),
            "reviewed_at": now_iso,
            "reviewed_by": admin["sub"],
        },
    )

    points_awarded = 0
    elapsed_minutes = 0.0
    unlocked_next_clue_id = None

    if req.decision == "approved":
        team = repo.get_user_by_id(sub["team_id"])
        clue = repo.get_clue(sub["clue_id"])
        prog = repo.get_progress(sub["team_id"], sub["clue_id"])

        if team and clue and prog and not prog.get("completed_at"):
            prior_completions = repo.count_clue_order_completions(
                clue["order_index"], exclude_team_id=sub["team_id"]
            )
            base_earned, elapsed_minutes = calculate_time_based_points(
                unlocked_at=prog["unlocked_at"],
                completed_at=now_iso,
                base_points=clue["base_points"],
                min_points=clue["min_points"],
                decay_per_min=clue["decay_per_min"],
            )
            points_awarded = base_earned + first_finder_bonus(prior_completions)
            repo.upsert_progress(
                sub["team_id"],
                sub["clue_id"],
                {"completed_at": now_iso, "points_awarded": points_awarded},
            )
            repo.update_user(
                sub["team_id"],
                {
                    "total_points": team["total_points"] + points_awarded,
                    "last_scored_at": now_iso,
                },
            )

            # Unlock next clue in order within the team's track
            clues = repo.list_clues(track_id=team.get("track_id"))
            for idx, c in enumerate(clues):
                if c["id"] == sub["clue_id"] and idx + 1 < len(clues):
                    next_clue = clues[idx + 1]
                    if not repo.get_progress(sub["team_id"], next_clue["id"]):
                        repo.upsert_progress(sub["team_id"], next_clue["id"], {"unlocked_at": now_iso})
                    unlocked_next_clue_id = next_clue["id"]
                    break

    return {
        "message": f"Submission {req.decision}.",
        "submission": updated_sub,
        "points_awarded": points_awarded,
        "elapsed_minutes": elapsed_minutes,
        "unlocked_next_clue_id": unlocked_next_clue_id,
    }


# ---------- Tracks (Workflows) ----------
@router.get("/tracks")
def admin_list_tracks(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    tracks = repo.list_tracks()
    all_clues = repo.list_clues()
    teams = repo.list_teams()
    result = []
    for tr in tracks:
        tid = tr["id"]
        result.append(
            {
                **tr,
                "clue_count": sum(1 for c in all_clues if c.get("track_id") == tid),
                "team_count": sum(1 for tm in teams if tm.get("track_id") == tid),
            }
        )
    return {"tracks": result}


@router.post("/tracks", status_code=status.HTTP_201_CREATED)
def admin_create_track(req: TrackCreateRequest, _admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    created = repo.create_track(req.model_dump())
    return {"track": created}


@router.put("/tracks/{track_id}")
def admin_update_track(
    track_id: str, req: TrackUpdateRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    repo = get_repo()
    updated = repo.update_track(track_id, req.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Track not found.")
    return {"track": updated}


@router.post("/tracks/{track_id}/clone", status_code=status.HTTP_201_CREATED)
def admin_clone_track(
    track_id: str, req: TrackCloneRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    repo = get_repo()
    cloned = repo.clone_track(track_id, req.name, req.description, req.color)
    if not cloned:
        raise HTTPException(status_code=404, detail="Source track not found.")
    return {"track": cloned}


@router.delete("/tracks/{track_id}")
def admin_delete_track(track_id: str, _admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    if len(repo.list_tracks()) <= 1:
        raise HTTPException(status_code=400, detail="Cannot delete the last remaining workflow track.")
    ok = repo.delete_track(track_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Track not found.")
    return {"deleted": True}


# ---------- Clues & Minigames CRUD ----------
@router.get("/clues")
def admin_list_clues(
    track_id: str | None = Query(default=None),
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    return {"clues": repo.list_clues(track_id=track_id)}


@router.post("/clues", status_code=status.HTTP_201_CREATED)
def admin_create_clue(req: ClueCreateRequest, _admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    clue_data = req.model_dump(exclude={"minigame"})
    if not clue_data.get("track_id"):
        tracks = repo.list_tracks()
        if tracks:
            clue_data["track_id"] = tracks[0]["id"]
    mg_data = req.minigame.model_dump()
    # SSRF / XSS validation on photo_match image URLs
    if mg_data["type"] == "photo_match":
        for item in mg_data.get("config", {}).get("items", []):
            item["image_url"] = validate_external_image_url(item.get("image_url", ""))
    created = repo.create_clue_with_minigame(clue_data, mg_data)
    return {"clue": created}


@router.put("/clues/{clue_id}")
def admin_update_clue(
    clue_id: str, req: ClueUpdateRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    repo = get_repo()
    clue_updates = req.model_dump(exclude={"minigame"}, exclude_none=True)
    mg_updates = req.minigame.model_dump() if req.minigame is not None else None
    if mg_updates and mg_updates["type"] == "photo_match":
        for item in mg_updates.get("config", {}).get("items", []):
            item["image_url"] = validate_external_image_url(item.get("image_url", ""))
    updated = repo.update_clue_with_minigame(clue_id, clue_updates, mg_updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Clue not found.")
    return {"clue": updated}


@router.delete("/clues/{clue_id}")
def admin_delete_clue(clue_id: str, _admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    ok = repo.delete_clue(clue_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Clue not found.")
    return {"deleted": True}


@router.post("/upload-asset")
async def upload_minigame_asset(
    file: UploadFile = File(...),
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    content = await file.read()
    safe_mime = validate_image_upload(content, file.content_type)
    url = repo.upload_image("minigame-assets", file.filename or "asset.jpg", content, safe_mime)
    return {"url": url}


# ---------- Live Team Workflow Output View ----------
@router.get("/workflow-status")
def admin_workflow_status(_admin: dict[str, Any] = Depends(require_admin)):
    """
    Returns each Track as a live workflow pipeline showing which teams are
    currently on each clue step (or at the Final Accusation / Case Solved).
    """
    repo = get_repo()
    tracks = repo.list_tracks()
    all_clues = repo.list_clues()
    teams = repo.list_teams()
    all_subs = repo.list_photo_submissions()
    all_acc = repo.list_final_accusations()

    # Index latest photo submission by (team_id, clue_id)
    latest_sub_map: dict[tuple[str, str], dict[str, Any]] = {}
    for s in all_subs:
        key = (s["team_id"], s["clue_id"])
        if key not in latest_sub_map:
            latest_sub_map[key] = s

    solved_final_teams = {a["team_id"] for a in all_acc if a.get("is_correct")}

    workflows = []
    for tr in tracks:
        tid = tr["id"]
        t_clues = [c for c in all_clues if c.get("track_id") == tid]
        t_teams = [tm for tm in teams if tm.get("track_id") == tid]

        nodes = [
            {
                "clue_id": c["id"],
                "order_index": c["order_index"],
                "code_name": c["code_name"],
                "title": c["title"],
                "location_hint": c["location_hint"],
                "minigame_type": c.get("minigame", {}).get("type") if c.get("minigame") else None,
                "teams": [],
            }
            for c in t_clues
        ]
        final_stage_teams: list[dict[str, Any]] = []
        solved_teams: list[dict[str, Any]] = []

        for tm in t_teams:
            prog_list = repo.get_team_progress_list(tm["id"])
            prog_by_clue = {p["clue_id"]: p for p in prog_list}
            team_badge = {
                "id": tm["id"],
                "team_name": tm["team_name"] or tm["username"],
                "total_points": tm["total_points"],
                "is_eliminated": tm["is_eliminated"],
                "status": "active",
            }

            if tm["id"] in solved_final_teams:
                solved_teams.append({**team_badge, "status": "solved"})
                continue

            placed = False
            for idx, c in enumerate(t_clues):
                p = prog_by_clue.get(c["id"])
                if not p or not p.get("completed_at"):
                    # This is the team's current active clue node
                    if p and p.get("minigame_solved_at"):
                        sub = latest_sub_map.get((tm["id"], c["id"]))
                        if sub and sub["status"] == "pending":
                            team_badge["status"] = "pending_review"
                        elif sub and sub["status"] == "rejected":
                            team_badge["status"] = "rejected"
                        else:
                            team_badge["status"] = "awaiting_photo"
                    else:
                        team_badge["status"] = "active"
                    nodes[idx]["teams"].append(team_badge)
                    placed = True
                    break

            if not placed:
                final_stage_teams.append({**team_badge, "status": "final_stage"})

        workflows.append(
            {
                "track": tr,
                "nodes": nodes,
                "final_stage_teams": final_stage_teams,
                "solved_teams": solved_teams,
            }
        )

    return {"workflows": workflows}


# ---------- Trivia & Famous Personalities Bank ----------
@router.get("/question-bank")
def admin_get_question_bank(_admin: dict[str, Any] = Depends(require_admin)):
    return {
        "trivia": DEFAULT_TRIVIA_BANK + _CUSTOM_TRIVIA_BANK,
        "personalities": DEFAULT_PERSONALITIES_BANK + _CUSTOM_PERSONALITIES_BANK,
    }


@router.post("/question-bank/trivia", status_code=status.HTTP_201_CREATED)
def admin_add_trivia_bank_item(
    req: BankTriviaCreateRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    if req.correct_index >= len(req.options):
        raise HTTPException(status_code=400, detail="correct_index out of range for options.")
    item = {"id": f"ctb-{uuid.uuid4().hex[:8]}", **req.model_dump()}
    _CUSTOM_TRIVIA_BANK.append(item)
    return {"item": item}


@router.post("/question-bank/personality", status_code=status.HTTP_201_CREATED)
def admin_add_personality_bank_item(
    req: BankPersonalityCreateRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    safe_url = validate_external_image_url(req.image_url)
    item = {
        "id": f"cfp-{uuid.uuid4().hex[:8]}",
        "name": req.name.strip(),
        "category": req.category.strip(),
        "image_url": safe_url,
    }
    _CUSTOM_PERSONALITIES_BANK.append(item)
    return {"item": item}


# ---------- Teams & Elimination ----------
@router.get("/teams")
def admin_list_teams(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    teams = repo.list_teams()
    tracks_by_id = {tr["id"]: tr for tr in repo.list_tracks()}
    all_clues = repo.list_clues()
    clue_ids_by_track: dict[str | None, set[str]] = {}
    for c in all_clues:
        clue_ids_by_track.setdefault(c.get("track_id"), set()).add(c["id"])

    result = []
    for idx, t in enumerate(teams, start=1):
        tid = t.get("track_id")
        track_clue_ids = clue_ids_by_track.get(tid, set())
        track_obj = tracks_by_id.get(tid) if tid else None
        prog = repo.get_team_progress_list(t["id"])
        completed = sum(1 for p in prog if p.get("completed_at") and p["clue_id"] in track_clue_ids)
        result.append(
            {
                "rank": idx,
                "id": t["id"],
                "username": t["username"],
                "team_name": t["team_name"] or t["username"],
                "members": t.get("members", ""),
                "track_id": tid,
                "track_name": track_obj["name"] if track_obj else None,
                "track_color": track_obj["color"] if track_obj else "#D4A359",
                "game_unlocked": t.get("game_unlocked", False),
                "total_points": t["total_points"],
                "completed_clues": completed,
                "total_clues": len(track_clue_ids),
                "is_eliminated": t["is_eliminated"],
                "eliminated_at": t.get("eliminated_at"),
                "last_scored_at": t.get("last_scored_at"),
                "created_at": t.get("created_at"),
            }
        )
    return {"teams": result}


@router.patch("/teams/{team_id}/track")
def admin_assign_team_track(
    team_id: str,
    req: AssignTeamTrackRequest,
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    team = repo.get_user_by_id(team_id)
    if not team or team["role"] != "team":
        raise HTTPException(status_code=404, detail="Team not found.")
    track = repo.get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found.")

    updated = repo.update_user(team_id, {"track_id": req.track_id})
    # Ensure Clue #1 of the newly assigned track is unlocked
    clues = repo.list_clues(track_id=req.track_id)
    if clues and not repo.get_progress(team_id, clues[0]["id"]):
        repo.upsert_progress(team_id, clues[0]["id"], {"unlocked_at": utc_now_iso()})
    return {"team": updated, "track": track}


@router.patch("/teams/{team_id}/eliminate")
def admin_toggle_eliminate_team(
    team_id: str,
    req: EliminateTeamRequest,
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    team = repo.get_user_by_id(team_id)
    if not team or team["role"] != "team":
        raise HTTPException(status_code=404, detail="Team not found.")

    updated = repo.update_user(
        team_id,
        {
            "is_eliminated": req.is_eliminated,
            "eliminated_at": utc_now_iso() if req.is_eliminated else None,
        },
    )
    return {"team": updated}


@router.delete("/teams/{team_id}")
def admin_delete_team(
    team_id: str,
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    team = repo.get_user_by_id(team_id)
    if not team or team["role"] != "team":
        raise HTTPException(status_code=404, detail="Team not found.")
    deleted = repo.delete_user(team_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Team not found.")
    return {"deleted": True, "team_id": team_id}


@router.patch("/teams/{team_id}/unlock")
def admin_toggle_team_game_unlock(
    team_id: str,
    req: TeamGameLockRequest,
    _admin: dict[str, Any] = Depends(require_admin),
):
    repo = get_repo()
    team = repo.get_user_by_id(team_id)
    if not team or team["role"] != "team":
        raise HTTPException(status_code=404, detail="Team not found.")

    now_iso = utc_now_iso()
    updated = repo.update_user(team_id, {"game_unlocked": req.game_unlocked})

    # When unlocking a team, ensure Clue #1 of their track starts with a fresh timer if not yet solved
    if req.game_unlocked:
        clues = repo.list_clues(track_id=team.get("track_id"))
        if clues:
            existing = repo.get_progress(team_id, clues[0]["id"])
            if not existing or not existing.get("minigame_solved_at"):
                repo.upsert_progress(team_id, clues[0]["id"], {"unlocked_at": now_iso})

    return {"team": updated}


@router.post("/game/unlock-all")
def admin_unlock_game_for_all(_admin: dict[str, Any] = Depends(require_admin)):
    """Open the main game for ALL registered teams and start Clue #1 timers fairly."""
    repo = get_repo()
    now_iso = utc_now_iso()
    cfg = repo.update_event_settings({"is_active": True})
    teams = repo.list_teams()
    unlocked_count = 0

    for t in teams:
        if t.get("is_eliminated"):
            continue
        repo.update_user(t["id"], {"game_unlocked": True})
        unlocked_count += 1
        clues = repo.list_clues(track_id=t.get("track_id"))
        if clues:
            existing = repo.get_progress(t["id"], clues[0]["id"])
            if not existing or not existing.get("minigame_solved_at"):
                repo.upsert_progress(t["id"], clues[0]["id"], {"unlocked_at": now_iso})

    return {"is_active": True, "unlocked_teams": unlocked_count, "settings": cfg}


@router.post("/game/lock-all")
def admin_lock_game_for_all(_admin: dict[str, Any] = Depends(require_admin)):
    """Close cases for ALL teams until Admin unlocks them again."""
    repo = get_repo()
    cfg = repo.update_event_settings({"is_active": False})
    teams = repo.list_teams()
    for t in teams:
        repo.update_user(t["id"], {"game_unlocked": False})
    return {"is_active": False, "locked_teams": len(teams), "settings": cfg}


# ---------- Event Settings & Accusations ----------
@router.get("/settings")
def admin_get_settings(_admin: dict[str, Any] = Depends(require_admin)):
    return {"settings": get_repo().get_event_settings()}


@router.patch("/settings")
def admin_update_settings(
    req: EventSettingsUpdateRequest,
    _admin: dict[str, Any] = Depends(require_admin),
):
    updated = get_repo().update_event_settings(req.model_dump(exclude_none=True))
    return {"settings": updated}


@router.get("/accusations")
def admin_list_accusations(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    teams_by_id = {t["id"]: t for t in repo.list_teams()}
    items = []
    for a in repo.list_final_accusations():
        team = teams_by_id.get(a["team_id"], {})
        items.append({**a, "team_name": team.get("team_name") or team.get("username", "Unknown Team")})
    return {"accusations": items}
