from typing import Any, Literal
from pydantic import BaseModel, Field


# ---------- Auth ----------
class TeamRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=40)
    password: str = Field(..., min_length=4, max_length=100)
    team_name: str = Field(..., min_length=2, max_length=60)
    members: str = Field(default="", max_length=300)
    join_code: str = Field(..., min_length=2, max_length=40)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=60)
    password: str = Field(..., min_length=1, max_length=128)
    mfa_code: str = Field(default="", max_length=20)


class BankTriviaCreateRequest(BaseModel):
    category: str = Field(default="General", max_length=40)
    question: str = Field(..., min_length=5, max_length=300)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_index: int = Field(..., ge=0)


class BankPersonalityCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    category: str = Field(default="Famous", max_length=40)
    image_url: str = Field(..., min_length=8, max_length=600)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


# ---------- Gameplay ----------
class GateSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


class MinigameSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)  # trivia
    selected_ids: list[str] = Field(default_factory=list)  # photo_match
    pin: str = ""  # pin_code


class FinalAccusationRequest(BaseModel):
    suspect: str = Field(..., min_length=2)
    weapon: str = Field(..., min_length=2)
    location: str = Field(..., min_length=2)
    secret_code: str = ""


# ---------- Admin ----------
class ReviewPhotoRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    admin_note: str = ""


class EliminateTeamRequest(BaseModel):
    is_eliminated: bool


class TeamGameLockRequest(BaseModel):
    game_unlocked: bool


class TrackCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)
    color: str = Field(default="#C81D25", max_length=20)
    is_active: bool = True


class TrackUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=300)
    color: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class TrackCloneRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)
    color: str = Field(default="#38BDF8", max_length=20)


class AssignTeamTrackRequest(BaseModel):
    track_id: str


class MinigameUpsert(BaseModel):
    type: Literal["trivia", "photo_match", "pin_code"]
    title: str
    instructions: str
    config: dict[str, Any]


class ClueCreateRequest(BaseModel):
    track_id: str | None = None
    order_index: int = Field(..., ge=1)
    code_name: str
    title: str
    briefing_text: str
    revealed_clue_text: str
    location_hint: str
    faculty_contact_hint: str = ""
    hint_1: str = ""
    hint_2: str = ""
    evidence_fragment: str = ""
    requires_photo_proof: bool = True
    photo_prompt: str = "Upload a team selfie with the physical clue or witness."
    base_points: int = Field(default=500, ge=50)
    min_points: int = Field(default=100, ge=0)
    decay_per_min: int = Field(default=5, ge=0)
    minigame: MinigameUpsert


class ClueUpdateRequest(BaseModel):
    track_id: str | None = None
    order_index: int | None = Field(default=None, ge=1)
    code_name: str | None = None
    title: str | None = None
    briefing_text: str | None = None
    revealed_clue_text: str | None = None
    location_hint: str | None = None
    faculty_contact_hint: str | None = None
    hint_1: str | None = None
    hint_2: str | None = None
    evidence_fragment: str | None = None
    requires_photo_proof: bool | None = None
    photo_prompt: str | None = None
    base_points: int | None = None
    min_points: int | None = None
    decay_per_min: int | None = None
    minigame: MinigameUpsert | None = None


class EventSettingsUpdateRequest(BaseModel):
    event_title: str | None = None
    event_subtitle: str | None = None
    join_code: str | None = None
    is_active: bool | None = None
    final_suspect: str | None = None
    final_weapon: str | None = None
    final_location: str | None = None
    final_secret_code: str | None = None
    final_bonus_points: int | None = None
    gate_penalty_seconds: int | None = Field(default=None, ge=0, le=300)
