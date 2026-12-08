import os

os.environ["DEMO_MODE"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_repo
from app.main import app
from app.question_bank import generate_gate_questions


def _pass_gate(clue_id: str, team_id: str, headers: dict[str, str]):
    qs = generate_gate_questions(clue_id, team_id)
    ans = {q["id"]: q["correct_index"] for q in qs}
    res = client.post(f"/api/game/clues/{clue_id}/submit-gate", headers=headers, json={"answers": ans})
    assert res.status_code == 200
    assert res.json()["passed"] is True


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

    # 3. Caseboard shows Clue 1 active and Clue 2 locked (5 clues in Crimson-7)
    board = client.get("/api/game/caseboard", headers=team_headers)
    assert board.status_code == 200
    clues = board.json()["clues"]
    assert len(clues) == 5
    assert clues[0]["status"] == "active"
    assert clues[1]["status"] == "locked"
    assert clues[0]["revealed_clue_text"] is None
    # Timed hints must remain hidden right after unlock
    assert clues[0]["hint_1"] is None
    assert clues[0]["hint_2"] is None

    # 4. Pass Clue 1 Pre-Clue Gate, then solve Clue 1 Trivia Minigame
    c1_id = clues[0]["id"]
    assert clues[0]["gate_passed"] is False
    assert len(clues[0]["gate_questions"]) == 2
    _pass_gate(c1_id, team_id, team_headers)

    solve1 = client.post(
        f"/api/game/clues/{c1_id}/submit-minigame",
        headers=team_headers,
        json={"answers": {"r1q1": 0, "r1q2": 1, "r1q3": 0}},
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
    _pass_gate(c2_id, team_id, team_headers)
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
    # Register 3 teams: should round-robin Route 1 -> Route 2 -> Route 3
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

    assert t1["user"]["track_name"] == "Team Red — Route 1"
    assert t2["user"]["track_name"] == "Team Blue — Route 2"
    assert t3["user"]["track_name"] == "Team Green — Route 3"

    # Squad Alpha & Squad Beta see completely different clues & locations
    b1 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t1['access_token']}"}).json()
    b2 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b1["clues"][0]["code_name"] == "CLUE R1"
    assert b2["clues"][0]["code_name"] == "CLUE B1"
    assert b1["clues"][0]["id"] != b2["clues"][0]["id"]

    # Admin clones Route 2 into Route 6 and reassigns Squad Gamma
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    tracks_res = client.get("/api/admin/tracks", headers=admin_headers).json()
    assert len(tracks_res["tracks"]) == 5
    track_b_id = t2["user"]["track_id"]

    cloned = client.post(
        f"/api/admin/tracks/{track_b_id}/clone",
        headers=admin_headers,
        json={"name": "Team Emerald — Route 6", "description": "Sports Wing -> Rooftop", "color": "#10B981"},
    )
    assert cloned.status_code == 201
    track_c_id = cloned.json()["track"]["id"]

    track_c_clues = client.get(f"/api/admin/clues?track_id={track_c_id}", headers=admin_headers).json()["clues"]
    assert len(track_c_clues) == 5

    reassign = client.patch(
        f"/api/admin/teams/{t3['user']['id']}/track",
        headers=admin_headers,
        json={"track_id": track_c_id},
    )
    assert reassign.status_code == 200
    assert reassign.json()["track"]["name"] == "Team Emerald — Route 6"

    b3 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t3['access_token']}"}).json()
    assert b3["track"]["id"] == track_c_id
    assert len(b3["clues"]) == 5
    assert b3["clues"][0]["status"] == "active"

    # Admin edits Route 6 name & edits its first clue title
    upd_track = client.put(
        f"/api/admin/tracks/{track_c_id}",
        headers=admin_headers,
        json={"name": "Team Emerald — Midnight Rooftop", "description": "Updated route", "color": "#22C55E"},
    )
    assert upd_track.status_code == 200
    assert upd_track.json()["track"]["name"] == "Team Emerald — Midnight Rooftop"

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
    assert len(b1_after["clues"]) == 5
    assert b2_after["cases_locked"] is True  # Team 2 is still locked!

    # 4. Admin clicks "Unlock Game for All Teams" -> Team 2 is now unlocked too!
    unlock_all = client.post("/api/admin/game/unlock-all", headers=admin_headers)
    assert unlock_all.status_code == 200
    assert unlock_all.json()["is_active"] is True

    b2_open = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    assert b2_open["cases_locked"] is False
    assert len(b2_open["clues"]) == 5
    assert b2_open["clues"][0]["status"] == "active"


def test_first_finder_bonus_squads_directory_and_admin_delete_team():
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    t1 = client.post(
        "/api/auth/register",
        json={"username": "first_sq", "password": "pw1234", "team_name": "First Squad", "members": "A, B", "join_code": "NOIR2026"},
    ).json()
    t2 = client.post(
        "/api/auth/register",
        json={"username": "second_sq", "password": "pw1234", "team_name": "Second Squad", "members": "C, D", "join_code": "NOIR2026"},
    ).json()

    h1 = {"Authorization": f"Bearer {t1['access_token']}"}
    h2 = {"Authorization": f"Bearer {t2['access_token']}"}

    # Squads directory isolates other squads' private members
    squads_res = client.get("/api/game/squads", headers=h1)
    assert squads_res.status_code == 200
    squads = squads_res.json()["squads"]
    assert len(squads) == 2
    other = next(s for s in squads if not s["is_self"])
    assert "members" not in other
    assert other["member_count"] == 2

    # Solve Clue 1 for both squads and approve Team 1 first, then Team 2 -> Team 1 gets higher first-finder bonus
    c1_t1 = client.get("/api/game/caseboard", headers=h1).json()["clues"][0]["id"]
    c1_t2 = client.get("/api/game/caseboard", headers=h2).json()["clues"][0]["id"]

    _pass_gate(c1_t1, t1["user"]["id"], h1)
    _pass_gate(c1_t2, t2["user"]["id"], h2)

    client.post(f"/api/game/clues/{c1_t1}/submit-minigame", headers=h1, json={"answers": {"r1q1": 0, "r1q2": 1}})
    client.post(f"/api/game/clues/{c1_t2}/submit-minigame", headers=h2, json={"answers": {"b1q1": 0, "b1q2": 2}})

    sub1 = client.post(
        f"/api/game/clues/{c1_t1}/upload-photo",
        headers=h1,
        files={"file": ("p1.jpg", b"\xff\xd8\xff\xe0fakejpegbytes", "image/jpeg")},
    ).json()["submission"]["id"]
    sub2 = client.post(
        f"/api/game/clues/{c1_t2}/upload-photo",
        headers=h2,
        files={"file": ("p2.jpg", b"\xff\xd8\xff\xe0fakejpegbytes", "image/jpeg")},
    ).json()["submission"]["id"]

    rev1 = client.post(f"/api/admin/submissions/{sub1}/review", headers=admin_headers, json={"decision": "approved"}).json()
    rev2 = client.post(f"/api/admin/submissions/{sub2}/review", headers=admin_headers, json={"decision": "approved"}).json()
    assert rev1["points_awarded"] > rev2["points_awarded"]

    # Admin deletes Second Squad
    del_res = client.delete(f"/api/admin/teams/{t2['user']['id']}", headers=admin_headers)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    squads_after = client.get("/api/game/squads", headers=h1).json()["squads"]
    assert len(squads_after) == 1
    assert squads_after[0]["team_name"] == "First Squad"


def test_pre_clue_gate_penalty_and_admin_setting():
    admin_token = _login(settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Admin updates penalty setting to 7 seconds
    upd = client.patch("/api/admin/settings", headers=admin_headers, json={"gate_penalty_seconds": 7})
    assert upd.status_code == 200
    assert upd.json()["settings"]["gate_penalty_seconds"] == 7

    reg = client.post(
        "/api/auth/register",
        json={"username": "gate_sq", "password": "pw1234", "team_name": "Gate Squad", "join_code": "NOIR2026"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    team_id = reg["user"]["id"]

    board = client.get("/api/game/caseboard", headers=headers).json()
    clue = board["clues"][0]
    assert clue["gate_passed"] is False
    assert clue["gate_penalty_seconds"] == 7
    assert clue["minigame"] is None  # hidden until gate is passed!

    # Cannot skip gate directly
    blocked = client.post(
        f"/api/game/clues/{clue['id']}/submit-minigame",
        headers=headers,
        json={"answers": {"r1q1": 0, "r1q2": 1}},
    )
    assert blocked.status_code == 403

    # Wrong gate answer triggers 7-second penalty
    qs = generate_gate_questions(clue["id"], team_id)
    wrong_ans = {q["id"]: (q["correct_index"] + 1) % 4 for q in qs}
    fail_res = client.post(
        f"/api/game/clues/{clue['id']}/submit-gate",
        headers=headers,
        json={"answers": wrong_ans},
    )
    assert fail_res.status_code == 200
    assert fail_res.json()["passed"] is False
    assert fail_res.json()["penalty_seconds"] == 7

    # Immediate retry during cooldown is blocked
    retry_res = client.post(
        f"/api/game/clues/{clue['id']}/submit-gate",
        headers=headers,
        json={"answers": {q["id"]: q["correct_index"] for q in qs}},
    )
    assert retry_res.status_code == 200
    assert retry_res.json()["passed"] is False


