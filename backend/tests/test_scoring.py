from datetime import datetime, timedelta, timezone

from app.scoring import calculate_time_based_points, evaluate_minigame, first_finder_bonus, sanitize_minigame_for_team


def test_time_based_points_fast_completion():
    start = datetime(2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(minutes=2)
    pts, elapsed = calculate_time_based_points(start, end, base_points=500, min_points=100, decay_per_min=5)
    assert elapsed == 2.0
    assert pts == 490


def test_time_based_points_respects_floor():
    start = datetime(2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(hours=4)
    pts, _ = calculate_time_based_points(start, end, base_points=500, min_points=150, decay_per_min=5)
    assert pts == 150


def test_evaluate_trivia_pass_and_fail():
    cfg = {
        "pass_score": 2,
        "questions": [
            {"id": "q1", "question": "A?", "options": ["x", "y"], "correct_index": 1},
            {"id": "q2", "question": "B?", "options": ["x", "y"], "correct_index": 0},
        ],
    }
    passed, _, details = evaluate_minigame("trivia", cfg, {"answers": {"q1": 1, "q2": 0}})
    assert passed is True
    assert details["correct"] == 2

    passed_fail, _, details_fail = evaluate_minigame("trivia", cfg, {"answers": {"q1": 0, "q2": 0}})
    assert passed_fail is False
    assert details_fail["correct"] == 1


def test_evaluate_photo_match_exact_set():
    cfg = {
        "prompt": "Pick scientists",
        "items": [
            {"id": "p1", "name": "Einstein", "image_url": "a.jpg", "is_correct": True},
            {"id": "p2", "name": "Shakespeare", "image_url": "b.jpg", "is_correct": False},
            {"id": "p3", "name": "Curie", "image_url": "c.jpg", "is_correct": True},
        ],
    }
    ok, _, _ = evaluate_minigame("photo_match", cfg, {"selected_ids": ["p3", "p1"]})
    assert ok is True

    bad, _, _ = evaluate_minigame("photo_match", cfg, {"selected_ids": ["p1"]})
    assert bad is False


def test_evaluate_pin_code_case_insensitive():
    cfg = {"secret_pin": "CRIMSON-42"}
    ok, _, _ = evaluate_minigame("pin_code", cfg, {"pin": "  crimson-42 "})
    assert ok is True

    ok_loc, _, _ = evaluate_minigame("pin_code", {"secret_pin": "DS Lab"}, {"pin": "  ds   lab "})
    assert ok_loc is True

    ok_alt, _, _ = evaluate_minigame(
        "pin_code",
        {"secret_pin": "DS Lab", "accepted_pins": ["Go to DS Lab", "DSLab"]},
        {"pin": "go to ds lab"},
    )
    assert ok_alt is True

    bad, _, _ = evaluate_minigame("pin_code", cfg, {"pin": "0000"})
    assert bad is False


def test_sanitize_minigame_strips_secrets():
    mg = {
        "id": "m1",
        "clue_id": "c1",
        "type": "pin_code",
        "title": "Vault",
        "instructions": "Enter PIN",
        "config": {"prompt": "PIN?", "secret_pin": "9999", "hint": "Ask witness"},
    }
    safe = sanitize_minigame_for_team(mg)
    assert "secret_pin" not in safe["config"]
    assert safe["config"]["hint"] == "Ask witness"


def test_first_finder_bonus_order():
    assert first_finder_bonus(0) == 100
    assert first_finder_bonus(1) == 60
    assert first_finder_bonus(2) == 30
    assert first_finder_bonus(3) == 0
