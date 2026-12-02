import hmac
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import create_access_token, get_current_user_payload, hash_password, verify_password
from app.config import settings
from app.database import get_repo, utc_now_iso
from app.schemas import AuthResponse, LoginRequest, TeamRegisterRequest
from app.security import rate_limit

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _public_user(user: dict[str, Any], repo=None) -> dict[str, Any]:
    track_id = user.get("track_id")
    track_name = None
    if track_id and repo is not None:
        tr = repo.get_track(track_id)
        if tr:
            track_name = tr["name"]
    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "team_name": user.get("team_name"),
        "members": user.get("members", ""),
        "track_id": track_id,
        "track_name": track_name,
        "game_unlocked": user.get("game_unlocked", False),
        "total_points": user.get("total_points", 0),
        "is_eliminated": user.get("is_eliminated", False),
        "eliminated_at": user.get("eliminated_at"),
    }


@router.get("/event-info")
def get_event_info():
    repo = get_repo()
    cfg = repo.get_event_settings()
    return {
        "event_title": cfg["event_title"],
        "event_subtitle": cfg["event_subtitle"],
        "is_active": cfg["is_active"],
        "admin_mfa_enabled": bool(settings.ADMIN_MFA_CODE),
    }


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("register", max_requests=12, window_seconds=60))],
)
def register_team(req: TeamRegisterRequest):
    repo = get_repo()
    cfg = repo.get_event_settings()

    if not hmac.compare_digest(req.join_code.strip().upper(), str(cfg["join_code"]).strip().upper()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Event Join Code. Check with the society organizers.",
        )

    if repo.get_user_by_username(req.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That username is already taken. Choose another team handle.",
        )

    assigned_track_id = repo.pick_next_round_robin_track_id()

    user = repo.create_user(
        {
            "username": req.username.strip(),
            "password_hash": hash_password(req.password),
            "role": "team",
            "team_name": req.team_name.strip(),
            "members": req.members.strip(),
            "track_id": assigned_track_id,
        }
    )

    # Unlock Clue #1 immediately only if the event is already open
    if cfg.get("is_active", False):
        clues = repo.list_clues(track_id=assigned_track_id)
        if clues:
            repo.upsert_progress(user["id"], clues[0]["id"], {"unlocked_at": utc_now_iso()})

    token = create_access_token(user)
    return AuthResponse(access_token=token, user=_public_user(user, repo))


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit("login", max_requests=20, window_seconds=60))],
)
def login(req: LoginRequest):
    repo = get_repo()
    user = repo.get_user_by_username(req.username)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    # Optional Admin MFA (2nd factor) when ADMIN_MFA_CODE is set in environment
    if user["role"] == "admin" and settings.ADMIN_MFA_CODE:
        if not req.mfa_code or not hmac.compare_digest(req.mfa_code.strip(), settings.ADMIN_MFA_CODE):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Admin MFA code required or invalid.",
            )

    # Ensure a team always has a track; unlock Clue #1 only if event/team is unlocked
    if user["role"] == "team":
        track_id = user.get("track_id")
        if not track_id:
            track_id = repo.pick_next_round_robin_track_id()
            if track_id:
                user = repo.update_user(user["id"], {"track_id": track_id}) or user
        cfg = repo.get_event_settings()
        if cfg.get("is_active", False) or user.get("game_unlocked", False):
            clues = repo.list_clues(track_id=track_id)
            if clues and not repo.get_progress(user["id"], clues[0]["id"]):
                repo.upsert_progress(user["id"], clues[0]["id"], {"unlocked_at": utc_now_iso()})

    token = create_access_token(user)
    return AuthResponse(access_token=token, user=_public_user(user, repo))


@router.get("/me")
def get_me(payload: dict[str, Any] = Depends(get_current_user_payload)):
    repo = get_repo()
    user = repo.get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")
    return _public_user(user, repo)
