"""Speaking assessor — bridges UI to AI speaking grading."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class SpeakingAssessor:
    """Orchestrates speaking assessment with AI."""

    def __init__(self, ai_client=None, db=None) -> None:
        from core.ai_client import get_ai_client
        from core.database import get_db
        self._ai = ai_client or get_ai_client()
        self.db = db or get_db()

    def assess(
        self,
        transcription: str,
        question: str = "",
        topic: str = "",
        part_number: int = 2,
    ) -> dict[str, Any]:
        """
        Assess a speaking response from its transcription.

        Returns full AI grading with 4 criteria, or empty result if AI unavailable.
        """
        if not transcription.strip():
            return {
                "error": "No transcription provided",
                "overall_band": 0.0,
            }

        if not self._ai.is_available:
            return {
                "fluency_coherence": {"score": 0, "justification": "AI not configured"},
                "lexical_resource": {"score": 0, "justification": ""},
                "grammatical_range": {"score": 0, "justification": ""},
                "pronunciation": {"score": 0, "justification": ""},
                "overall_band": 0.0,
                "strengths": [],
                "weaknesses": [],
                "improvement_tips": [],
                "ai_reviewed": False,
            }

        try:
            from ai.speaking_grader import SpeakingGrader
            grader = SpeakingGrader(self._ai)
            return grader.grade(transcription, topic, question, part_number)
        except Exception as e:
            logger.error("Speaking assessment failed: %s", e)
            return {"error": str(e), "overall_band": 0.0}
