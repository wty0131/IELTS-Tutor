"""Speaking module manager — question bank, session management."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from core.database import get_db, LearningSessionRepository
from core.models import LearningSession
from core.config import get_config

logger = logging.getLogger(__name__)


class SpeakingManager:
    """Manages speaking question bank and session tracking."""

    PART_NAMES = {
        1: "Introduction & Interview",
        2: "Individual Long Turn (Cue Card)",
        3: "Two-way Discussion",
    }

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.session_repo = LearningSessionRepository(self.db)
        self.config = get_config()

    def get_question_bank(self) -> dict[str, list[dict[str, Any]]]:
        """Get speaking questions organized by part."""
        topics_path = Path(__file__).parent.parent.parent / "data" / "topics.json"
        try:
            with open(topics_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            data = {"ielts_topics": []}

        bank: dict[str, list[dict]] = {"Part 1": [], "Part 2": [], "Part 3": []}

        for topic in data.get("ielts_topics", []):
            topic_name = topic.get("name", "")
            subtopics = topic.get("subtopics", [])

            # Part 1: personal questions
            part1_questions = [
                f"Do you like {topic_name.lower()}? Why or why not?",
                f"How often do you think about {topic_name.lower()} in your daily life?",
                f"Did you learn about {topic_name.lower()} when you were younger?",
                f"What aspect of {topic_name.lower()} interests you the most?",
            ]
            for q in part1_questions:
                bank["Part 1"].append({"topic": topic_name, "question": q})

            # Part 2: cue cards
            for st in subtopics[:3]:
                st_readable = st.replace("_", " ")
                cue = {
                    "topic": topic_name,
                    "cue_card": f"Describe a recent development in {st_readable} that you find interesting.",
                    "bullet_points": [
                        f"What the development is",
                        f"How you learned about it",
                        f"Why it is significant",
                        f"And explain how it might affect {topic_name.lower()} in the future",
                    ],
                }
                bank["Part 2"].append(cue)

            # Part 3: discussion
            part3_questions = [
                f"How do you think {topic_name.lower()} will change in the next 20 years?",
                f"What are the biggest challenges facing {topic_name.lower()} today?",
                f"Some people argue that governments should invest more in {topic_name.lower()}. Do you agree?",
                f"How does {topic_name.lower()} affect different generations differently?",
            ]
            for q in part3_questions[:2]:
                bank["Part 3"].append({"topic": topic_name, "question": q})

        return bank

    def get_random_questions(self, part: int) -> dict[str, Any]:
        """Get a random question set for a specific speaking part."""
        import random
        bank = self.get_question_bank()
        part_key = f"Part {part}"

        if part == 2:
            items = bank.get(part_key, [])
            return random.choice(items) if items else {"cue_card": "No questions available", "bullet_points": []}

        items = bank.get(part_key, [])
        return random.choice(items) if items else {"question": "No questions available"}

    def start_session(self, part_number: int, question: str) -> int:
        session = LearningSession(
            module="speaking",
            activity_type=f"part{part_number}_practice",
            notes=question,
        )
        return self.session_repo.insert(session)

    def end_session(
        self,
        session_id: int,
        duration_seconds: int,
        transcript: str,
        band_score: float = 0.0,
    ) -> None:
        session = self.session_repo.get_by_id(session_id)
        if session:
            session.duration_seconds = duration_seconds
            session.score = band_score
            session.notes = f"{session.notes}\n\nTRANSCRIPT:\n{transcript[:500]}"
            self.session_repo.update(session)

    def get_time_limit(self, part_number: int) -> int:
        """Get time limit in seconds for each part."""
        limits = {
            1: self.config.get("modules.speaking.part1_answer_seconds", 30),
            2: self.config.get("modules.speaking.part2_speak_seconds", 120),
            3: self.config.get("modules.speaking.part3_answer_seconds", 60),
        }
        return limits.get(part_number, 60)

    def get_stats(self) -> dict[str, Any]:
        sessions = self.session_repo.get_by_module("speaking", limit=30)
        total = len(sessions)
        avg_score = sum(s.score for s in sessions if s.score > 0)
        scored = sum(1 for s in sessions if s.score > 0)

        return {
            "sessions_completed": total,
            "avg_band": round(avg_score / scored, 1) if scored > 0 else 0,
            "sessions_scored": scored,
        }
