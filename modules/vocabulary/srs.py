"""SM-2 spaced repetition algorithm implementation."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from dataclasses import dataclass


@dataclass
class SRSResult:
    """Result of an SM-2 review update."""
    ease_factor: float
    interval_days: int
    repetitions: int
    next_review: str
    state: str


def sm2_update(
    quality: int,
    ease_factor: float = 2.5,
    interval_days: int = 0,
    repetitions: int = 0,
    current_state: str = "new",
) -> SRSResult:
    """
    SM-2 algorithm: schedule the next review of a flashcard.

    quality: 0-5 rating from user
        0 — complete blackout
        1 — incorrect, but remembered upon seeing answer
        2 — incorrect, but answer seemed easy to recall
        3 — correct, but required significant effort
        4 — correct, after some hesitation
        5 — perfect response, no hesitation

    Returns SRSResult with updated parameters.
    """
    if quality < 0 or quality > 5:
        raise ValueError("Quality must be 0-5")

    if quality >= 3:
        # Correct response
        if repetitions == 0:
            interval_days = 1
        elif repetitions == 1:
            interval_days = 6
        else:
            interval_days = max(1, round(interval_days * ease_factor))

        repetitions += 1
    else:
        # Incorrect response — reset
        repetitions = 0
        interval_days = 1

    # Update ease factor
    ease_factor = max(
        1.3,
        ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
    )

    # Determine state
    if repetitions >= 5 and ease_factor >= 2.5:
        state = "mastered"
    elif repetitions >= 2:
        state = "review"
    elif repetitions >= 1:
        state = "learning"
    else:
        state = "new"

    next_review_date = date.today() + timedelta(days=interval_days)

    return SRSResult(
        ease_factor=round(ease_factor, 2),
        interval_days=interval_days,
        repetitions=repetitions,
        next_review=next_review_date.isoformat(),
        state=state,
    )


def get_due_reviews(db) -> list:
    """Get all user_vocab records due for review today."""
    from core.database import UserVocabRepository
    repo = UserVocabRepository(db)
    return repo.get_due_reviews()


def process_review(db, user_vocab_id: int, quality: int):
    """Process a single flashcard review and persist the result."""
    from core.database import UserVocabRepository
    repo = UserVocabRepository(db)

    uv = repo.get_by_id(user_vocab_id)
    if uv is None:
        raise ValueError(f"UserVocab {user_vocab_id} not found")

    result = sm2_update(
        quality=quality,
        ease_factor=uv.ease_factor,
        interval_days=uv.interval_days,
        repetitions=uv.repetitions,
        current_state=uv.state,
    )

    uv.ease_factor = result.ease_factor
    uv.interval_days = result.interval_days
    uv.repetitions = result.repetitions
    uv.next_review = result.next_review
    uv.last_review = datetime.now().isoformat()
    uv.state = result.state
    uv.total_attempts += 1
    if quality >= 3:
        uv.total_correct += 1
        uv.correct_streak += 1
    else:
        uv.correct_streak = 0

    repo.update(uv)
    return result
