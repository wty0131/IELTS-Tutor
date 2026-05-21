"""Dictation exercise engine — sentence-level dictation with scoring."""
from __future__ import annotations

import re
from typing import Any


class DictationEngine:
    """Orchestrates dictation exercises: split text into sentences, score responses."""

    def __init__(self) -> None:
        pass

    def prepare_sentences(self, text: str, max_sentences: int = 10) -> list[str]:
        """
        Split article text into dictation-ready sentences.
        Filters out very short (< 5 words) and very long (> 30 words) sentences.
        """
        raw = re.split(r"(?<=[.!?])\s+", text)
        sentences = []
        for s in raw:
            s = s.strip()
            word_count = len(s.split())
            if 4 <= word_count <= 35 and not s.startswith("("):
                sentences.append(s)
        return sentences[:max_sentences]

    def score_sentence(self, original: str, user_input: str) -> dict[str, Any]:
        """
        Compare user dictation against original sentence.
        Returns {accuracy, original, user, errors, word_count, correct_count}.
        """
        orig_words = self._normalize(original).split()
        user_words = self._normalize(user_input).split()

        orig_len = max(len(orig_words), 1)
        user_len = len(user_words)

        # Simple word-by-word comparison with alignment
        correct = 0
        errors: list[dict] = []

        for i in range(min(len(orig_words), len(user_words))):
            if orig_words[i].lower() == user_words[i].lower():
                correct += 1
            else:
                errors.append({
                    "position": i,
                    "expected": orig_words[i],
                    "got": user_words[i],
                })

        # Missing words
        if user_len < len(orig_words):
            for i in range(user_len, len(orig_words)):
                errors.append({
                    "position": i,
                    "expected": orig_words[i],
                    "got": "(missing)",
                })

        # Extra words
        if user_len > len(orig_words):
            for i in range(len(orig_words), user_len):
                errors.append({
                    "position": i,
                    "expected": "(nothing)",
                    "got": user_words[i],
                })

        accuracy = round(correct / orig_len * 100, 1)

        return {
            "accuracy": accuracy,
            "original": original,
            "user_input": user_input,
            "errors": errors,
            "word_count": orig_len,
            "correct_count": correct,
        }

    def score_session(self, results: list[dict]) -> dict[str, Any]:
        """Aggregate scores across a full dictation session."""
        if not results:
            return {"overall_accuracy": 0, "total_words": 0, "correct_words": 0}

        total_words = sum(r["word_count"] for r in results)
        correct_words = sum(r["correct_count"] for r in results)
        overall = round(correct_words / total_words * 100, 1) if total_words > 0 else 0

        return {
            "overall_accuracy": overall,
            "total_words": total_words,
            "correct_words": correct_words,
            "sentences_completed": len(results),
            "perfect_sentences": sum(1 for r in results if r["accuracy"] >= 99),
        }

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize text for comparison: lowercase, collapse whitespace, remove extra punctuation."""
        text = text.lower().strip()
        text = re.sub(r"[,.!?;:'\"]+", "", text)
        text = re.sub(r"\s+", " ", text)
        return text
