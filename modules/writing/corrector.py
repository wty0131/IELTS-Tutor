"""Writing corrector — bridges UI to AI grading."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class WritingCorrector:
    """Orchestrates essay correction with AI + local grammar checking."""

    def __init__(self, ai_client=None, db=None) -> None:
        from core.ai_client import get_ai_client
        from core.database import get_db
        self._ai = ai_client or get_ai_client()
        self.db = db or get_db()

    def correct(
        self,
        essay: str,
        topic: str = "",
        task_type: str = "Task 2",
        use_ai: bool = True,
    ) -> dict[str, Any]:
        """
        Run full correction pipeline on an essay.

        Returns:
            {
                "ai_grading": { ... },       # Full AI grading result
                "grammar_issues": [ ... ],   # Local grammar check results
                "word_count": int,
                "overall_band": float,
            }
        """
        result: dict[str, Any] = {
            "ai_grading": None,
            "grammar_issues": [],
            "word_count": len(essay.split()),
            "overall_band": 0.0,
        }

        # Local grammar check (always runs)
        try:
            from modules.writing.grammar import check_grammar
            result["grammar_issues"] = check_grammar(essay)
        except Exception as e:
            logger.warning("Grammar check failed: %s", e)

        # AI grading (if available)
        if use_ai and self._ai.is_available:
            try:
                from ai.writing_grader import WritingGrader
                grader = WritingGrader(self._ai)
                grading = grader.grade(essay, topic, task_type)
                result["ai_grading"] = grading
                result["overall_band"] = grading.get("overall_band", 0.0)
            except Exception as e:
                logger.error("AI grading failed: %s", e)

        return result

    def get_model_answer(self, topic: str, task_type: str = "Task 2") -> str:
        """Generate a model answer for reference."""
        if self._ai.is_available:
            from ai.writing_grader import WritingGrader
            grader = WritingGrader(self._ai)
            return grader.generate_model_answer(topic, task_type)
        return "Model answer unavailable (AI not configured)."
