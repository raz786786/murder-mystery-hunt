import os

os.environ["DEMO_MODE"] = "true"

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_repo
from app.main import app
from app.security import (
    rate_limiter,
    sanitize_postgrest_ilike,
    validate_external_image_url,
    validate_image_upload,
)


@pytest.fixture(autouse=True)
def reset_state():
    get_repo().reset()
    rate_limiter.reset()
    yield


client = TestClient(app)


def _admin_headers():
    res = client.post(
        "/api/auth/login",
        json={"username": settings.ADMIN_USERNAME, "password": settings.ADMIN_PASSWORD},
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_security_headers_present():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert "max-age=" in res.headers["strict-transport-security"]


def test_csrf_blocks_browser_origin_without_custom_header():
    blocked = client.post(
        "/api/auth/login",
        headers={"Origin": "https://evil.example.com"},
        json={"username": "admin", "password": "wrong"},
    )
    assert blocked.status_code == 403

    allowed = client.post(
        "/api/auth/login",
        headers={"Origin": "https://murder-mystery-hunt-qd4i.vercel.app", "X-Requested-With": "XMLHttpRequest"},
        json={"username": settings.ADMIN_USERNAME, "password": settings.ADMIN_PASSWORD},
    )
    assert allowed.status_code == 200


def test_magic_byte_file_upload_validation():
    assert validate_image_upload(b"\xff\xd8\xff\xe0validjpeg", "image/jpeg") == "image/jpeg"
    assert validate_image_upload(b"\x89PNG\r\n\x1a\nvalidpng", "image/png") == "image/png"

    with pytest.raises(HTTPException) as exc:
        validate_image_upload(b"<svg onload=alert(1)>", "image/svg+xml")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc2:
        validate_image_upload(b"<html>fake jpeg</html>", "image/jpeg")
    assert exc2.value.status_code == 400


def test_ssrf_url_guard():
    ok = validate_external_image_url("https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg")
    assert ok.startswith("https://")

    for bad_url in [
        "http://169.254.169.254/latest/meta-data/",
        "https://127.0.0.1/admin",
        "https://localhost/secret",
        "javascript:alert(1)",
        "file:///etc/passwd",
    ]:
        with pytest.raises(HTTPException):
            validate_external_image_url(bad_url)


def test_postgrest_filter_sanitization():
    assert sanitize_postgrest_ilike("admin*,id.eq.1()") == "adminid.eq.1"


def test_idor_blocks_team_from_other_track_clue():
    t1 = client.post(
        "/api/auth/register",
        json={"username": "team_a", "password": "pw1234", "team_name": "Team A", "join_code": "NOIR2026"},
    ).json()
    t2 = client.post(
        "/api/auth/register",
        json={"username": "team_b", "password": "pw1234", "team_name": "Team B", "join_code": "NOIR2026"},
    ).json()

    b2 = client.get("/api/game/caseboard", headers={"Authorization": f"Bearer {t2['access_token']}"}).json()
    track_b_clue_id = b2["clues"][0]["id"]

    # Team A tries to submit minigame for Team B's clue -> must be 403 Forbidden
    idor = client.post(
        f"/api/game/clues/{track_b_clue_id}/submit-minigame",
        headers={"Authorization": f"Bearer {t1['access_token']}"},
        json={"answers": {"bq1": 1, "bq2": 2, "bq3": 0}},
    )
    assert idor.status_code == 403


def test_login_rate_limiting():
    for _ in range(20):
        client.post("/api/auth/login", json={"username": "nobody", "password": "wrong"})
    blocked = client.post("/api/auth/login", json={"username": "nobody", "password": "wrong"})
    assert blocked.status_code == 429


def test_admin_workflow_status_and_question_bank():
    # Register 2 teams so Track A & Track B each have 1 active squad
    client.post(
        "/api/auth/register",
        json={"username": "flow1", "password": "pw1234", "team_name": "Flow Squad 1", "join_code": "NOIR2026"},
    )
    client.post(
        "/api/auth/register",
        json={"username": "flow2", "password": "pw1234", "team_name": "Flow Squad 2", "join_code": "NOIR2026"},
    )

    headers = _admin_headers()
    wf = client.get("/api/admin/workflow-status", headers=headers)
    assert wf.status_code == 200
    workflows = wf.json()["workflows"]
    assert len(workflows) == 2
    assert workflows[0]["nodes"][0]["teams"][0]["team_name"] == "Flow Squad 1"
    assert workflows[1]["nodes"][0]["teams"][0]["team_name"] == "Flow Squad 2"

    bank = client.get("/api/admin/question-bank", headers=headers)
    assert bank.status_code == 200
    assert len(bank.json()["trivia"]) >= 18
    assert len(bank.json()["personalities"]) >= 12


def test_team_cannot_access_admin_or_other_teams_private_data():
    t1 = client.post(
        "/api/auth/register",
        json={"username": "secret_handle_1", "password": "pw1234", "team_name": "Squad One", "members": "Alice, Bob", "join_code": "NOIR2026"},
    ).json()
    t2 = client.post(
        "/api/auth/register",
        json={"username": "secret_handle_2", "password": "pw1234", "team_name": "Squad Two", "members": "Charlie, Dana", "join_code": "NOIR2026"},
    ).json()

    t1_headers = {"Authorization": f"Bearer {t1['access_token']}"}

    # 1. Team 1 is blocked (403) from ALL admin endpoints
    for admin_url in [
        "/api/admin/overview",
        "/api/admin/teams",
        "/api/admin/submissions",
        "/api/admin/clues",
        "/api/admin/tracks",
        "/api/admin/workflow-status",
        "/api/admin/question-bank",
        "/api/admin/settings",
    ]:
        res = client.get(admin_url, headers=t1_headers)
        assert res.status_code == 403, f"Expected 403 on {admin_url}, got {res.status_code}"

    # 2. Leaderboard hides other teams' private username, members, and internal team_id
    lb = client.get("/api/game/leaderboard", headers=t1_headers).json()["leaderboard"]
    other_rows = [r for r in lb if not r["is_self"]]
    assert len(other_rows) == 1
    assert "username" not in other_rows[0]
    assert "members" not in other_rows[0]
    assert "team_id" not in other_rows[0]

    # 3. Team 1 cannot skip ahead to Clue #2 before solving Clue #1
    b1 = client.get("/api/game/caseboard", headers=t1_headers).json()
    clue2_id = b1["clues"][1]["id"]
    skip_attempt = client.post(
        f"/api/game/clues/{clue2_id}/submit-minigame",
        headers=t1_headers,
        json={"selected_ids": ["p1", "p3"]},
    )
    assert skip_attempt.status_code == 403

