"""Flesch-Kincaid + AWL density → IELTS band mapping."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

# Lazy-loaded AWL word set
_awl_set: set[str] | None = None


def _load_awl() -> set[str]:
    """Load AWL headwords into a set for fast lookup."""
    global _awl_set
    if _awl_set is not None:
        return _awl_set

    awl_path = Path(__file__).parent.parent / "data" / "awl.json"
    try:
        with open(awl_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        words: set[str] = set()
        for sublist_words in data.get("headwords", {}).values():
            for word in sublist_words:
                words.add(word.lower())
        _awl_set = words
        logger.info("Loaded %d AWL headwords", len(_awl_set))
        return _awl_set
    except (FileNotFoundError, json.JSONDecodeError):
        logger.warning("AWL file not loadable, using empty set")
        _awl_set = set()
        return _awl_set


def _simple_tokenize(text: str) -> list[str]:
    """Tokenize text into lowercase word tokens (letters only)."""
    return re.findall(r"[a-zA-Z]+", text.lower())


def flesch_kincaid_reading_ease(text: str) -> float:
    """
    Calculate Flesch-Kincaid Reading Ease score.
    Score range: 0-100 (lower = harder, higher = easier).

    Formula: 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
    """
    sentences = _count_sentences(text)
    words = _simple_tokenize(text)
    word_count = len(words)

    if word_count == 0 or sentences == 0:
        return 0.0

    syllable_count = sum(_count_syllables(w) for w in words)

    score = (
        206.835
        - 1.015 * (word_count / sentences)
        - 84.6 * (syllable_count / word_count)
    )
    return max(0.0, min(100.0, score))


def flesch_kincaid_grade(text: str) -> float:
    """
    Calculate Flesch-Kincaid Grade Level (US school grade).
    Formula: 0.39 * (words/sentences) + 11.8 * (syllables/words) - 15.59
    """
    sentences = _count_sentences(text)
    words = _simple_tokenize(text)
    word_count = len(words)

    if word_count == 0 or sentences == 0:
        return 0.0

    syllable_count = sum(_count_syllables(w) for w in words)
    return 0.39 * (word_count / sentences) + 11.8 * (syllable_count / word_count) - 15.59


def awl_density(text: str) -> float:
    """
    Calculate the density of AWL words in text.
    Returns: fraction of word tokens that are AWL headwords (0.0 - 1.0).
    """
    awl = _load_awl()
    if not awl:
        return 0.0

    tokens = _simple_tokenize(text)
    if not tokens:
        return 0.0

    awl_count = sum(1 for t in tokens if t in awl)
    return awl_count / len(tokens)


def calculate_ielts_band(
    text: str,
    fk_score: float | None = None,
    awl_dens: float | None = None,
) -> dict:
    """
    Map text difficulty to an estimated IELTS band score (5.0-9.0).

    Returns dict with full breakdown:
        - ielts_band: final band score
        - fk_score: Flesch-Kincaid Reading Ease
        - fk_grade: Flesch-Kincaid Grade Level
        - awl_density: fraction of AWL tokens
        - base_band: band from FK score alone
        - awl_adjustment: band adjustment from AWL density
    """
    if fk_score is None:
        fk_score = flesch_kincaid_reading_ease(text)
    if awl_dens is None:
        awl_dens = awl_density(text)

    fk_grade = flesch_kincaid_grade(text)

    # FK Reading Ease → base IELTS band (calibrated for news/academic texts)
    # Typical scores: academic papers 0-30, Economist 30-45, Guardian 40-55, BBC 45-60
    if fk_score <= 15:
        base_band = 9.0
    elif fk_score <= 25:
        base_band = 8.5
    elif fk_score <= 35:
        base_band = 8.0
    elif fk_score <= 42:
        base_band = 7.5
    elif fk_score <= 50:
        base_band = 7.0
    elif fk_score <= 55:
        base_band = 6.5
    elif fk_score <= 60:
        base_band = 6.0
    elif fk_score <= 70:
        base_band = 5.5
    else:
        base_band = 5.0

    # AWL density → adjustment
    if awl_dens >= 0.12:
        awl_adj = 0.5
    elif awl_dens >= 0.08:
        awl_adj = 0.3
    elif awl_dens >= 0.05:
        awl_adj = 0.0
    else:
        awl_adj = -0.3

    final_band = round(max(5.0, min(9.0, base_band + awl_adj)) * 2) / 2

    return {
        "ielts_band": final_band,
        "fk_score": round(fk_score, 1),
        "fk_grade": round(fk_grade, 1),
        "awl_density": round(awl_dens, 3),
        "base_band": base_band,
        "awl_adjustment": awl_adj,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _count_sentences(text: str) -> int:
    """Count sentences using punctuation boundaries."""
    # Split on ., !, ? followed by space or newline
    sentences = re.split(r"[.!?]+[\s\n]+", text)
    return len([s for s in sentences if len(s.split()) >= 2])


def _count_syllables(word: str) -> int:
    """Approximate syllable count for English words."""
    word = word.lower()
    if len(word) <= 3:
        return 1

    # Count vowel groups
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_vowel = ch in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel

    # Subtract silent 'e' at end
    if word.endswith("e") and count > 1:
        count -= 1

    # Handle common endings
    if word.endswith("le") and len(word) > 3 and word[-3] not in vowels:
        count += 1

    # Handle -ed, -es endings
    if word.endswith(("ed", "es")) and len(word) > 4:
        count = max(1, count - 1)

    return max(1, count)
