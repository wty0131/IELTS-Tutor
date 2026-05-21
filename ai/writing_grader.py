"""Writing grader — IELTS essay assessment via Claude + self-review."""
from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class WritingGrader:
    """Grade IELTS writing tasks (Task 1 & Task 2) using Claude API."""

    def __init__(self, ai_client=None) -> None:
        from core.ai_client import get_ai_client
        self._ai = ai_client or get_ai_client()

    def grade(
        self,
        essay: str,
        topic: str = "",
        task_type: str = "Task 2",
    ) -> dict[str, Any]:
        """
        Grade an essay and return structured feedback.

        Returns:
            {
                "task_achievement": score + justification,
                "coherence_cohesion": score + justification,
                "lexical_resource": score + justification,
                "grammatical_range": score + justification,
                "overall_band": float,
                "corrections": [{original, corrected, explanation}],
                "model_paragraph": str,
                "general_feedback": str,
                "ai_reviewed": bool,
                "review_issues": []
            }
        """
        from ai.prompts import WRITING_GRADING_SYSTEM, WRITING_GRADING_PROMPT

        prompt = WRITING_GRADING_PROMPT.format(
            task_type=task_type,
            topic=topic,
            essay=essay[:6000],
        )

        # Pass 1: Generate grading
        result = self._ai.send_with_self_review(
            prompt=prompt,
            system=WRITING_GRADING_SYSTEM,
            review_type="writing_correction",
            temperature=0.3,  # Low temp for consistency
        )

        # Parse reviewed output first, fall back to raw if that fails
        parsed = self._parse_grading(result["reviewed_output"] or "")
        if parsed.get("overall_band", 0) <= 0 and result["raw_output"]:
            parsed = self._parse_grading(result["raw_output"])

        parsed["ai_reviewed"] = True
        parsed["review_issues"] = result.get("issues", [])

        return parsed

    def _parse_grading(self, text: str) -> dict[str, Any]:
        """Parse JSON grading response with fallback to defaults."""
        defaults = {
            "task_achievement": {"score": 0, "justification": ""},
            "coherence_cohesion": {"score": 0, "justification": ""},
            "lexical_resource": {"score": 0, "justification": ""},
            "grammatical_range": {"score": 0, "justification": ""},
            "overall_band": 0.0,
            "corrections": [],
            "model_paragraph": "",
            "general_feedback": "",
        }

        if not text:
            return defaults

        try:
            json_match = re.search(r"\{[\s\S]*\}", text)
            if json_match:
                data = json.loads(json_match.group())
                return {**defaults, **data}
        except (json.JSONDecodeError, AttributeError):
            pass

        return defaults

    def generate_model_answer(self, topic: str, task_type: str = "Task 2") -> str:
        """Generate a band 7.5-8.0 model answer for a given topic."""
        prompt = (
            f"Write a band 7.5-8.0 IELTS Writing {task_type} model essay on this topic:\n\n"
            f"{topic}\n\n"
            f"Requirements:\n"
            f"- 250-300 words (Task 2) or 150-200 words (Task 1)\n"
            f"- Clear introduction, body paragraphs, conclusion\n"
            f"- Academic vocabulary appropriate for band 7.5+\n"
            f"- Complex sentence structures without errors\n"
            f"- Fully addresses the prompt\n"
        )
        system = "You are an IELTS examiner writing model answers for students."
        return self._ai.send(prompt, system=system, temperature=0.7)


def grade_essay(essay: str, topic: str = "", task_type: str = "Task 2") -> dict[str, Any]:
    """Convenience function for one-off grading."""
    grader = WritingGrader()
    return grader.grade(essay, topic, task_type)
