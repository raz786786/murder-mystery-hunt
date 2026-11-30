from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import create_access_token, get_current_user_payload, hash_password, verify_password
from app.database import get_repo, utc_now_iso
from app.schemas import AuthResponse, LoginRequest, TeamRegisterRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "team_name": user.get("team_name"),
        "members": user.get("members", ""),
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
    }


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_team(req: TeamRegisterRequest):
    repo = get_repo()
    cfg = repo.get_event_settings()

    if req.join_code.strip().upper() != str(cfg["join_code"]).strip().upper():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Event Join Code. Check with the society organizers.",
        )

    if repo.get_user_by_username(req.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That username is already taken. Choose another team handle.",
        )

    user = repo.create_user(
        {
            "username": req.username.strip(),
            "password_hash": hash_password(req.password),
            "role": "team",
            "team_name": req.team_name.strip(),
            "members": req.members.strip(),
        }
    )

    # Unlock Clue #1 immediately on registration
    clues = repo.list_clues()
    if clues:
        repo.upsert_progress(user["id"], clues[0]["id"], {"unlocked_at": utc_now_iso()})

    token = create_access_token(user)
    return AuthResponse(access_token=token, user=_public_user(user))


@router.post("/login", response_model=AuthResponse)
def login(req: LoginRequest):
    repo = get_repo()
    user = repo.get_user_by_username(req.username)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    # Ensure a team always has Clue #1 unlocked
    if user["role"] == "team":
        clues = repo.list_clues()
        if clues and not repo.get_progress(user["id"], clues[0]["id"]):
            repo.upsert_progress(user["id"], clues[0]["id"], {"unlocked_at": utc_now_iso()})

    token = create_access_token(user)
    return AuthResponse(access_token=token, user=_public_user(user))


@router.get("/me")
def get_me(payload: dict[str, Any] = Depends(get_current_user_payload)):
    repo = get_repo()
    user = repo.get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")
    return _public_user(user)
