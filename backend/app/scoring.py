from datetime import datetime, timezone
from math import floor
from typing import Any


def parse_iso_dt(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def first_finder_bonus(prior_completions: int) -> int:
    """
    Award a speed-order bonus so the first teams to clear a stage earn more points.
    1st team -> +100, 2nd team -> +60, 3rd team -> +30, 4th+ -> 0.
    """
    if prior_completions <= 0:
        return 100
    if prior_completions == 1:
        return 60
    if prior_completions == 2:
        return 30
    return 0


def calculate_time_based_points(
    unlocked_at: str | datetime,
    completed_at: str | datetime,
    base_points: int = 500,
    min_points: int = 100,
    decay_per_min: int = 5,
) -> tuple[int, float]:
    """
    Calculate speed-based score for completing a clue.
    Returns (points_awarded, elapsed_minutes).
    Faster teams earn closer to base_points; slower teams floor at min_points.
    """
    start = parse_iso_dt(unlocked_at)
    end = parse_iso_dt(completed_at)
    elapsed_seconds = max(0.0, (end - start).total_seconds())
    elapsed_minutes = round(elapsed_seconds / 60.0, 2)
    penalty = floor(elapsed_minutes * max(0, decay_per_min))
    points = max(min_points, base_points - penalty)
    return int(points), elapsed_minutes


def evaluate_minigame(
    minigame_type: str,
    config: dict[str, Any],
    submission: dict[str, Any],
) -> tuple[bool, str, dict[str, Any]]:
    """
    Evaluate a team's minigame submission.
    Returns (passed: bool, message: str, details: dict).
    """
    if minigame_type == "trivia":
        questions = config.get("questions", [])
        pass_score = int(config.get("pass_score", len(questions)))
        answers = submission.get("answers", {})  # { question_id: selected_index }
        correct_count = 0
        for q in questions:
            qid = str(q.get("id"))
            if qid in answers and int(answers[qid]) == int(q.get("correct_index", -1)):
                correct_count += 1
        passed = correct_count >= pass_score
        msg = (
            f"Forensic check passed ({correct_count}/{len(questions)} correct)! Clue unsealed."
            if passed
            else f"Only {correct_count}/{len(questions)} correct. You need at least {pass_score} to unlock this clue."
        )
        return passed, msg, {"correct": correct_count, "total": len(questions), "required": pass_score}

    if minigame_type == "photo_match":
        items = config.get("items", [])
        expected_ids = {str(item["id"]) for item in items if item.get("is_correct")}
        selected_ids = {str(x) for x in submission.get("selected_ids", [])}
        passed = bool(expected_ids) and (selected_ids == expected_ids)
        msg = (
            "Suspect lineup verified! Diary cipher unlocked."
            if passed
            else "Incorrect personality selection. Re-examine the portraits and try again."
        )
        return passed, msg, {"expected_count": len(expected_ids), "selected_count": len(selected_ids)}

    if minigame_type == "pin_code":
        norm = lambda v: " ".join(str(v).strip().upper().split())
        accepted = {norm(config.get("secret_pin", ""))}
        for alt in config.get("accepted_pins", []) or []:
            if str(alt).strip():
                accepted.add(norm(alt))
        accepted.discard("")
        entered_pin = norm(submission.get("pin", ""))
        passed = bool(accepted) and (entered_pin in accepted)
        msg = (
            "Clearance PIN accepted! Classified intel unlocked."
            if passed
            else "Invalid PIN / Code. Double-check with the clue or campus witness."
        )
        return passed, msg, {}

    return False, f"Unsupported minigame type: {minigame_type}", {}


def sanitize_minigame_for_team(minigame: dict[str, Any]) -> dict[str, Any]:
    """Strip secret answers/PINs before sending minigame payload to teams."""
    mg_type = minigame.get("type")
    cfg = minigame.get("config", {})
    safe_cfg: dict[str, Any] = {}

    if mg_type == "trivia":
        safe_cfg = {
            "pass_score": cfg.get("pass_score", len(cfg.get("questions", []))),
            "questions": [
                {
                    "id": q.get("id"),
                    "question": q.get("question"),
                    "options": q.get("options", []),
                }
                for q in cfg.get("questions", [])
            ],
        }
    elif mg_type == "photo_match":
        safe_cfg = {
            "prompt": cfg.get("prompt", "Select the matching personalities:"),
            "required_count": sum(1 for item in cfg.get("items", []) if item.get("is_correct")),
            "items": [
                {
                    "id": item.get("id"),
                    "name": item.get("name"),
                    "image_url": item.get("image_url"),
                }
                for item in cfg.get("items", [])
            ],
        }
    elif mg_type == "pin_code":
        safe_cfg = {
            "prompt": cfg.get("prompt", "Enter the secret PIN / code:"),
            "hint": cfg.get("hint", ""),
        }

    return {
        "id": minigame.get("id"),
        "clue_id": minigame.get("clue_id"),
        "type": mg_type,
        "title": minigame.get("title"),
        "instructions": minigame.get("instructions"),
        "config": safe_cfg,
    }
