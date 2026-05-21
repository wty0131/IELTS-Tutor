"""Speaking grader — IELTS speaking assessment via Claude + self-review."""
from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class SpeakingGrader:
    """Grade IELTS speaking responses on 4 criteria using Claude API."""

    def __init__(self, ai_client=None) -> None:
        from core.ai_client import get_ai_client
        self._ai = ai_client or get_ai_client()

    def grade(
        self,
        response_text: str,
        topic: str = "",
        question: str = "",
        part_number: int = 2,
    ) -> dict[str, Any]:
        """
        Grade a speaking response (transcribed) and return structured feedback.

        Returns:
            {
                "fluency_coherence": {score, justification},
                "lexical_resource": {score, justification},
                "grammatical_range": {score, justification},
                "pronunciation": {score, justification},
                "overall_band": float,
                "strengths": [...],
                "weaknesses": [...],
                "improvement_tips": [...],
                "ai_reviewed": bool,
                "review_issues": [...]
            }
        """
        from ai.prompts import SPEAKING_GRADING_SYSTEM, SPEAKING_GRADING_PROMPT

        if not response_text.strip():
            return self._empty_result()

        prompt = SPEAKING_GRADING_PROMPT.format(
            part_number=part_number,
            topic=topic,
            question=question,
            response=response_text[:3000],
        )

        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=SPEAKING_GRADING_SYSTEM,
            review_type="speaking_assessment",
            temperature=0.3,
        )

        parsed = self._parse_grading(result["reviewed_output"] or "")
        if parsed.get("overall_band", 0) <= 0 and result["raw_output"]:
            parsed = self._parse_grading(result["raw_output"])
        parsed["ai_reviewed"] = True
        parsed["review_issues"] = result.get("issues", [])
        return parsed

    def _parse_grading(self, text: str) -> dict[str, Any]:
        defaults = {
            "fluency_coherence": {"score": 0, "justification": ""},
            "lexical_resource": {"score": 0, "justification": ""},
            "grammatical_range": {"score": 0, "justification": ""},
            "pronunciation": {"score": 0, "justification": ""},
            "overall_band": 0.0,
            "strengths": [],
            "weaknesses": [],
            "improvement_tips": [],
        }

        if not text:
            return defaults

        try:
            json_match = re.search(r"\{[\s\S]*\}", text)
            if json_match:
                return {**defaults, **json.loads(json_match.group())}
        except (json.JSONDecodeError, AttributeError):
            pass

        return defaults

    def _empty_result(self) -> dict[str, Any]:
        return {
            "fluency_coherence": {"score": 0, "justification": "No response provided"},
            "lexical_resource": {"score": 0, "justification": ""},
            "grammatical_range": {"score": 0, "justification": ""},
            "pronunciation": {"score": 0, "justification": ""},
            "overall_band": 0.0,
            "strengths": [],
            "weaknesses": [],
            "improvement_tips": ["Record your response and try again."],
            "ai_reviewed": False,
            "review_issues": [],
        }


def grade_speaking(
    response_text: str,
    topic: str = "",
    question: str = "",
    part_number: int = 2,
) -> dict[str, Any]:
    """Convenience function."""
    grader = SpeakingGrader()
    return grader.grade(response_text, topic, question, part_number)
