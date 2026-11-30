import os

os.environ["DEMO_MODE"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_repo
from app.main import app


@pytest.fixture(autouse=True)
def reset_demo_db():
    repo = get_repo()
    repo.reset()
    yield


client = TestClient(app)


def _login(username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_full_murder_mystery_competition_flow():
    # 1. Team registration rejects wrong join code
    bad_reg = client.post(
        "/api/auth/register",
        json={
            "username": "sleuths",
            "password": "secret",
            "team_name": "Midnight Sleuths",
            "members": "Ali, Sara",
            "join_code": "WRONG",
        },
    )
    assert bad_reg.status_code == 400

    # 2. Team registers with valid join code
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "sleuths",
            "password": "secret",
            "team_name": "Midnight Sleuths",
            "members": "Ali, Sara",
            "join_code": "NOIR2026",
        },
    )
    assert reg.status_code == 201
    team_token = reg.json()["access_token"]
    team_id = reg.json()["user"]["id"]
    team_headers = {"Authorization": f"Bearer {team_token}"}

    # 3. Caseboard shows Clue 1 active and Clue 2 locked
    board = client.get("/api/game/caseboard", headers=team_headers)
    assert board.status_code == 200
    clues = board.json()["clues"]
    assert len(clues) == 4
    assert clues[0]["status"] == "active"
    assert clues[1]["status"] == "locked"
    assert clues[0]["revealed_clue_text"] is None

    # 4. Solve Clue 1 Trivia Minigame
    c1_id = clues[0]["id"]
    solve1 = client.post(
        f"/api/game/clues/{c1_id}/submit-minigame",
        headers=team_headers,
        json={"answers": {"q1": 1, "q2": 2, "q3": 0}},
    )
    assert solve1.status_code == 200
    assert solve1.json()["passed"] is True
    assert solve1.json()["revealed_clue_text"]

    # 5. Upload team photo proof for Clue 1
    upload1 = client.post(
        f"/api/game/clues/{c1_id}/upload-photo",
        headers=team_headers,
        files={"file": ("selfie.jpg", b"\xff\xd8\xff\xe0fakejpegbytes", "image/jpeg")},
        data={"caption": "Found envelope #01!"},
    )
    assert upload1.status_code == 200
    sub_id = upload1.json()["submission"]["id"]

    # 6. Admin logs in, sees pending photo, and approves it
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    pending = client.get("/api/admin/submissions?status=pending", headers=admin_headers)
    assert pending.status_code == 200
    assert len(pending.json()["submissions"]) == 1

    review = client.post(
        f"/api/admin/submissions/{sub_id}/review",
        headers=admin_headers,
        json={"decision": "approved", "admin_note": "Great selfie!"},
    )
    assert review.status_code == 200
    assert review.json()["points_awarded"] > 0
    assert review.json()["unlocked_next_clue_id"] == clues[1]["id"]

    # 7. Verify Clue 2 (Famous Personality Photo Match) is now unlocked & solve it
    board2 = client.get("/api/game/caseboard", headers=team_headers).json()
    assert board2["clues"][0]["status"] == "completed"
    assert board2["clues"][1]["status"] == "active"
    assert board2["team"]["total_points"] > 0

    c2_id = clues[1]["id"]
    solve2 = client.post(
        f"/api/game/clues/{c2_id}/submit-minigame",
        headers=team_headers,
        json={"selected_ids": ["p1", "p3"]},
    )
    assert solve2.status_code == 200
    assert solve2.json()["passed"] is True

    # 8. Admin eliminates the team -> team is blocked from further gameplay
    elim = client.patch(
        f"/api/admin/teams/{team_id}/eliminate",
        headers=admin_headers,
        json={"is_eliminated": True},
    )
    assert elim.status_code == 200
    assert elim.json()["team"]["is_eliminated"] is True

    blocked_upload = client.post(
        f"/api/game/clues/{c2_id}/upload-photo",
        headers=team_headers,
        files={"file": ("selfie2.jpg", b"\xff\xd8\xff\xe0fakejpegbytes", "image/jpeg")},
    )
    assert blocked_upload.status_code == 403
