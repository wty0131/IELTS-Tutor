"""AI question generation for Reading/Listening modules."""
from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class AIQuestionGenerator:
    """Generate IELTS-format questions using Claude API."""

    def __init__(self, ai_client=None) -> None:
        from core.ai_client import get_ai_client
        self._ai = ai_client or get_ai_client()

    def generate_reading_questions(
        self,
        article_text: str,
        article_title: str = "",
        question_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Generate reading comprehension questions from article text.

        Returns list of question dicts with: type, question, options, answer, explanation, paragraph_ref
        """
        if question_types is None:
            question_types = ["true_false_ng", "multiple_choice", "sentence_completion"]

        from ai.prompts import READING_QUESTION_SYSTEM, READING_QUESTION_PROMPT

        prompt = READING_QUESTION_PROMPT.format(
            title=article_title,
            text=article_text[:4000],
            question_types=", ".join(question_types),
        )

        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=READING_QUESTION_SYSTEM,
            review_type="question_gen",
            temperature=0.7,
        )

        return self._parse_questions(result["reviewed_output"] or result["raw_output"])

    def generate_speaking_questions(self, context: str) -> dict[str, Any]:
        """Generate IELTS Speaking Parts 1-3 questions from a topic context."""
        from ai.prompts import SPEAKING_TOPIC_SYSTEM, SPEAKING_TOPIC_PROMPT

        prompt = SPEAKING_TOPIC_PROMPT.format(context=context[:2000])

        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=SPEAKING_TOPIC_SYSTEM,
            review_type="question_gen",
            temperature=0.7,
        )

        return self._parse_speaking_questions(result["reviewed_output"] or result["raw_output"])

    def generate_writing_task(self, article_title: str, article_content: str) -> dict[str, Any]:
        """Generate an IELTS Writing Task 2 question from a news article."""
        from ai.prompts import WRITING_TASK_SYSTEM, WRITING_TASK_PROMPT

        prompt = WRITING_TASK_PROMPT.format(
            title=article_title,
            content=article_content[:3000],
        )

        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=WRITING_TASK_SYSTEM,
            review_type="question_gen",
            temperature=0.7,
        )

        return self._parse_writing_task(result["reviewed_output"] or result["raw_output"])

    def generate_example_sentences(self, words: list[str]) -> list[dict[str, str]]:
        """Generate example sentences for vocabulary words."""
        from ai.prompts import VOCAB_EXAMPLE_SYSTEM, VOCAB_EXAMPLE_PROMPT

        prompt = VOCAB_EXAMPLE_PROMPT.format(words=", ".join(words[:10]))

        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=VOCAB_EXAMPLE_SYSTEM,
            review_type="vocab_examples",
            temperature=0.7,
        )

        return self._parse_vocab_examples(result["reviewed_output"] or result["raw_output"])

    def _parse_questions(self, text: str) -> list[dict[str, Any]]:
        if not text:
            return []
        try:
            json_match = re.search(r"\[[\s\S]*\]", text)
            if json_match:
                return json.loads(json_match.group())
        except (json.JSONDecodeError, AttributeError):
            pass
        return []

    def _parse_speaking_questions(self, text: str) -> dict[str, Any]:
        defaults = {"topic": "", "part1": [], "part2": {}, "part3": []}
        if not text:
            return defaults
        try:
            json_match = re.search(r"\{[\s\S]*\}", text)
            if json_match:
                return {**defaults, **json.loads(json_match.group())}
        except (json.JSONDecodeError, AttributeError):
            pass
        return defaults

    def _parse_writing_task(self, text: str) -> dict[str, Any]:
        defaults = {"topic": "", "question": "", "task_type": "opinion", "source_news": ""}
        if not text:
            return defaults
        try:
            json_match = re.search(r"\{[\s\S]*\}", text)
            if json_match:
                return {**defaults, **json.loads(json_match.group())}
        except (json.JSONDecodeError, AttributeError):
            pass
        return defaults

    def _parse_vocab_examples(self, text: str) -> list[dict[str, str]]:
        if not text:
            return []
        try:
            json_match = re.search(r"\[[\s\S]*\]", text)
            if json_match:
                return json.loads(json_match.group())
        except (json.JSONDecodeError, AttributeError):
            pass
        return []
