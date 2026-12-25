"""Deterministic FSRS-inspired DSR spaced-repetition scheduler wired to TEAS.

Inspired by open-spaced-repetition/free-spaced-repetition-scheduler (MIT).
Offline-safe, pure Python stdlib, zero external network calls.
Enforces TEAS mastery separation: M = 0.6 * H + 0.4 * R.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

# School-friendly delayed-retention target windows (days)
TARGET_WINDOWS = (3, 7, 14)

RATING_AGAIN = 1
RATING_HARD = 2
RATING_GOOD = 3
RATING_EASY = 4


@dataclass(frozen=True)
class ReviewCard:
    card_id: str
    chapter_id: str
    question_id: str
    difficulty: float = 5.0  # [1.0, 10.0]
    stability_days: float = 1.0  # >= 0.5
    reps: int = 0
    lapses: int = 0
    last_reviewed_utc: str = ""
    next_due_utc: str = ""


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def retrievability(stability_days: float, elapsed_days: float) -> float:
    """Power-law forgetting curve: R(t, S) = (1 + t / (9 * S))^-1."""
    s = max(0.5, float(stability_days))
    t = max(0.0, float(elapsed_days))
    return round(1.0 / (1.0 + t / (9.0 * s)), 4)


def update_card(
    card: ReviewCard,
    rating: int,
    elapsed_days: float = 0.0,
    now_utc: str | None = None,
) -> Dict[str, Any]:
    """Deterministically advance a ReviewCard given rating (1..4) and elapsed days."""
    if rating not in (RATING_AGAIN, RATING_HARD, RATING_GOOD, RATING_EASY):
        raise ValueError(f"rating must be 1..4, got {rating!r}")

    now_dt = (
        datetime.fromisoformat(now_utc.replace("Z", "+00:00"))
        if now_utc
        else datetime.now(timezone.utc)
    )
    r_prev = retrievability(card.stability_days, elapsed_days)

    d_delta = {
        RATING_AGAIN: 1.2,
        RATING_HARD: 0.4,
        RATING_GOOD: -0.15,
        RATING_EASY: -0.6,
    }[rating]
    new_d = round(_clamp(card.difficulty + d_delta, 1.0, 10.0), 3)

    if rating == RATING_AGAIN:
        new_s = round(max(0.5, card.stability_days * 0.4), 3)
        interval_days = 1
        new_lapses = card.lapses + 1
    elif card.reps == 0:
        # First successful review snaps cleanly onto school-friendly delayed windows
        new_s = {RATING_HARD: 1.5, RATING_GOOD: 3.0, RATING_EASY: 7.0}[rating]
        interval_days = {RATING_HARD: 1, RATING_GOOD: 3, RATING_EASY: 7}[rating]
        new_lapses = card.lapses
    else:
        mult = {
            RATING_HARD: 1.2,
            RATING_GOOD: 2.0 + (1.0 - r_prev) * 0.8,
            RATING_EASY: 2.8 + (1.0 - r_prev) * 1.2,
        }[rating]
        difficulty_factor = 1.15 - (new_d - 1.0) * 0.04
        new_s = round(max(1.0, card.stability_days * mult * difficulty_factor), 3)
        raw_interval = max(1, int(round(new_s)))
        # Snap intervals up to the 3/7/14-day windows when close, else cap at 60d
        if raw_interval <= 2:
            interval_days = raw_interval
        elif raw_interval <= 4:
            interval_days = 3
        elif raw_interval <= 9:
            interval_days = 7
        elif raw_interval <= 18:
            interval_days = 14
        else:
            interval_days = min(60, raw_interval)
        new_lapses = card.lapses

    due_dt = now_dt + timedelta(days=interval_days)
    next_card = ReviewCard(
        card_id=card.card_id,
        chapter_id=card.chapter_id,
        question_id=card.question_id,
        difficulty=new_d,
        stability_days=new_s,
        reps=card.reps + 1,
        lapses=new_lapses,
        last_reviewed_utc=now_dt.isoformat(),
        next_due_utc=due_dt.isoformat(),
    )
    idem_key = hashlib.sha256(
        f"{card.card_id}|{card.reps}|{rating}|{interval_days}".encode("utf-8")
    ).hexdigest()

    return {
        "card": asdict(next_card),
        "rating": rating,
        "elapsed_days": float(elapsed_days),
        "retrievability_at_review": r_prev,
        "interval_days": interval_days,
        "idempotency_key": idem_key,
    }


def compute_teas_mastery(human_score_h: float, retention_score_r: float) -> float:
    """Deterministic TEAS formula: M = 0.6 * H + 0.4 * R (clamped to [0.0, 1.0])."""
    h = _clamp(float(human_score_h), 0.0, 1.0)
    r = _clamp(float(retention_score_r), 0.0, 1.0)
    return round(0.6 * h + 0.4 * r, 4)


def to_logical_delta(update_result: Dict[str, Any], source_job_id: str = "fsrs_local") -> Dict[str, Any]:
    """Emit a versioned logical-delta record safe for transactional SQLite import."""
    c = update_result["card"]
    return {
        "schema_version": "2.0.0",
        "event_type": "fsrs_review_scheduled",
        "source_job_id": source_job_id,
        "idempotency_key": update_result["idempotency_key"],
        "chapter_id": c["chapter_id"],
        "question_id": c["question_id"],
        "card_id": c["card_id"],
        "interval_days": update_result["interval_days"],
        "next_due_utc": c["next_due_utc"],
        "stability_days": c["stability_days"],
        "difficulty": c["difficulty"],
    }
