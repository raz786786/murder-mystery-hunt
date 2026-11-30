from typing import Any
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.auth import require_admin
from app.database import get_repo, utc_now_iso
from app.schemas import (
    ClueCreateRequest,
    ClueUpdateRequest,
    EliminateTeamRequest,
    EventSettingsUpdateRequest,
    ReviewPhotoRequest,
)
from app.scoring import calculate_time_based_points

router = APIRouter(prefix="/api/admin", tags=["admin"])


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
            points_awarded, elapsed_minutes = calculate_time_based_points(
                unlocked_at=prog["unlocked_at"],
                completed_at=now_iso,
                base_points=clue["base_points"],
                min_points=clue["min_points"],
                decay_per_min=clue["decay_per_min"],
            )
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

            # Unlock next clue in order
            clues = repo.list_clues()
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


# ---------- Clues & Minigames CRUD ----------
@router.get("/clues")
def admin_list_clues(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    return {"clues": repo.list_clues()}


@router.post("/clues", status_code=status.HTTP_201_CREATED)
def admin_create_clue(req: ClueCreateRequest, _admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    clue_data = req.model_dump(exclude={"minigame"})
    mg_data = req.minigame.model_dump()
    created = repo.create_clue_with_minigame(clue_data, mg_data)
    return {"clue": created}


@router.put("/clues/{clue_id}")
def admin_update_clue(
    clue_id: str, req: ClueUpdateRequest, _admin: dict[str, Any] = Depends(require_admin)
):
    repo = get_repo()
    clue_updates = req.model_dump(exclude={"minigame"}, exclude_none=True)
    mg_updates = req.minigame.model_dump() if req.minigame is not None else None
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
    if not content:
        raise HTTPException(status_code=400, detail="Empty file.")
    url = repo.upload_image("minigame-assets", file.filename or "asset.jpg", content, file.content_type or "image/jpeg")
    return {"url": url}


# ---------- Teams & Elimination ----------
@router.get("/teams")
def admin_list_teams(_admin: dict[str, Any] = Depends(require_admin)):
    repo = get_repo()
    teams = repo.list_teams()
    clues = repo.list_clues()
    total_clues = len(clues)

    result = []
    for idx, t in enumerate(teams, start=1):
        prog = repo.get_team_progress_list(t["id"])
        completed = sum(1 for p in prog if p.get("completed_at"))
        result.append(
            {
                "rank": idx,
                "id": t["id"],
                "username": t["username"],
                "team_name": t["team_name"] or t["username"],
                "members": t.get("members", ""),
                "total_points": t["total_points"],
                "completed_clues": completed,
                "total_clues": total_clues,
                "is_eliminated": t["is_eliminated"],
                "eliminated_at": t.get("eliminated_at"),
                "last_scored_at": t.get("last_scored_at"),
                "created_at": t.get("created_at"),
            }
        )
    return {"teams": result}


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
