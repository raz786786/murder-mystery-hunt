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


def test_multi_track_round_robin_and_admin_workflow():
    # Register 3 teams: should round-robin Track A -> Track B -> Track A
    def reg_team(username: str, team_name: str):
        r = client.post(
            "/api/auth/register",
            json={
                "username": username,
                "password": "password123",
                "team_name": team_name,
                "members": "Student 1, Student 2",
                "join_code": "NOIR2026",
            },
        )
        assert r.status_code == 201
        return r.json()

    t1 = reg_team("alpha", "Squad Alpha")
    t2 = reg_team("beta", "Squad Beta")
    t3 = reg_team("gamma", "Squad Gamma")

    assert t1["user"]["track_name"] == "Track A — Crimson Trail"
    assert t2["user"]["track_name"] == "Track B — Shadow Trail"
    assert t3["user"]["track_name"] == "Track A — Crimson Trail"

    # Squad Alpha & Squad Beta see completely different clues & locations
    b1 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t1['access_token']}"}).json()
    b2 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b1["clues"][0]["code_name"] == "CASE FILE #01"
    assert b2["clues"][0]["code_name"] == "SHADOW FILE #01"
    assert b1["clues"][0]["id"] != b2["clues"][0]["id"]

    # Admin clones Track B into Track C and reassigns Squad Gamma to Track C
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    tracks_res = client.get("/api/admin/tracks", headers=admin_headers).json()
    assert len(tracks_res["tracks"]) == 2
    track_b_id = t2["user"]["track_id"]

    cloned = client.post(
        f"/api/admin/tracks/{track_b_id}/clone",
        headers=admin_headers,
        json={"name": "Track C — Emerald Trail", "description": "Sports Wing -> Rooftop", "color": "#10B981"},
    )
    assert cloned.status_code == 201
    track_c_id = cloned.json()["track"]["id"]

    track_c_clues = client.get(f"/api/admin/clues?track_id={track_c_id}", headers=admin_headers).json()["clues"]
    assert len(track_c_clues) == 4

    reassign = client.patch(
        f"/api/admin/teams/{t3['user']['id']}/track",
        headers=admin_headers,
        json={"track_id": track_c_id},
    )
    assert reassign.status_code == 200
    assert reassign.json()["track"]["name"] == "Track C — Emerald Trail"

    b3 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t3['access_token']}"}).json()
    assert b3["track"]["id"] == track_c_id
    assert len(b3["clues"]) == 4
    assert b3["clues"][0]["status"] == "active"

    # Admin edits Track C name & edits its first clue title
    upd_track = client.put(
        f"/api/admin/tracks/{track_c_id}",
        headers=admin_headers,
        json={"name": "Track C — Midnight Rooftop", "description": "Updated route", "color": "#22C55E"},
    )
    assert upd_track.status_code == 200
    assert upd_track.json()["track"]["name"] == "Track C — Midnight Rooftop"

    first_clue_id = track_c_clues[0]["id"]
    upd_clue = client.put(
        f"/api/admin/clues/{first_clue_id}",
        headers=admin_headers,
        json={"title": "Updated Rooftop Clue", "location_hint": "Rooftop Helipad"},
    )
    assert upd_clue.status_code == 200
    assert upd_clue.json()["clue"]["title"] == "Updated Rooftop Clue"
    assert upd_clue.json()["clue"]["location_hint"] == "Rooftop Helipad"


def test_cases_locked_until_admin_unlocks_team_or_all():
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Admin locks cases for all teams before the event starts
    lock_res = client.post("/api/admin/game/lock-all", headers=admin_headers)
    assert lock_res.status_code == 200
    assert lock_res.json()["is_active"] is False

    # 2. Two teams register while event is locked
    t1 = client.post(
        "/api/auth/register",
        json={"username": "early1", "password": "pw1234", "team_name": "Early Squad 1", "join_code": "NOIR2026"},
    ).json()
    t2 = client.post(
        "/api/auth/register",
        json={"username": "early2", "password": "pw1234", "team_name": "Early Squad 2", "join_code": "NOIR2026"},
    ).json()

    # Both teams see cases_locked=True and empty clues list
    b1 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t1['access_token']}"}).json()
    b2 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b1["cases_locked"] is True
    assert b1["clues"] == []
    assert b2["cases_locked"] is True

    # 3. Admin unlocks ONLY Team 1
    u1 = client.patch(
        f"/api/admin/teams/{t1['user']['id']}/unlock",
        headers=admin_headers,
        json={"game_unlocked": True},
    )
    assert u1.status_code == 200

    b1_after = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t1['access_token']}"}).json()
    b2_after = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b1_after["cases_locked"] is False
    assert len(b1_after["clues"]) == 4
    assert b2_after["cases_locked"] is True  # Team 2 is still locked!

    # 4. Admin clicks "Unlock Game for All Teams" -> Team 2 is now unlocked too!
    unlock_all = client.post("/api/admin/game/unlock-all", headers=admin_headers)
    assert unlock_all.status_code == 200
    assert unlock_all.json()["is_active"] is True

    b2_open = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b2_open["cases_locked"] is False
    assert len(b2_open["clues"]) == 4
    assert b2_open["clues"][0]["status"] == "active"


