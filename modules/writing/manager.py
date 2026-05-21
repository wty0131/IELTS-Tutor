"""Writing module manager — task bank, essay sessions, prompts."""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from core.database import get_db, LearningSessionRepository
from core.models import LearningSession
from core.config import get_config

logger = logging.getLogger(__name__)


class WritingManager:
    """Manages writing tasks, essay submissions, and writing sessions."""

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.session_repo = LearningSessionRepository(self.db)
        self.config = get_config()

    def get_task_bank(self) -> list[dict[str, Any]]:
        """Get all available writing tasks (Task 1 + Task 2)."""
        topics_path = Path(__file__).parent.parent.parent / "data" / "topics.json"
        try:
            with open(topics_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            data = {"ielts_topics": []}

        tasks: list[dict[str, Any]] = []

        # Task 1 templates (data description)
        task1_templates = [
            "The {topic} shows data on {subtopic}. Summarize the information by selecting and reporting the main features, and make comparisons where relevant.",
            "The chart illustrates changes in {subtopic} over time. Write a report describing the main trends.",
        ]
        # Task 2 templates (essay)
        task2_templates = [
            "Some people believe that {topic} will have significant positive effects on society. Others argue that the risks outweigh the benefits. Discuss both views and give your own opinion.",
            "In many countries, {subtopic} has become a pressing issue. What are the causes of this problem, and what measures can be taken to solve it?",
            "To what extent do you agree or disagree that {topic} is the most important factor in {subtopic}?",
        ]

        for topic_data in data.get("ielts_topics", []):
            topic_name = topic_data.get("name", "")
            for subtopic in topic_data.get("subtopics", [])[:2]:
                # Task 1
                for tpl in task1_templates[:1]:
                    tasks.append({
                        "task_type": "Task 1",
                        "topic": topic_name,
                        "question": tpl.format(topic=topic_name, subtopic=subtopic.replace("_", " ")),
                        "min_words": self.config.get("modules.writing.task1_min_words", 150),
                        "time_minutes": self.config.get("modules.writing.task1_time_minutes", 20),
                    })
                # Task 2
                for tpl in task2_templates[:1]:
                    tasks.append({
                        "task_type": "Task 2",
                        "topic": topic_name,
                        "question": tpl.format(topic=topic_name, subtopic=subtopic.replace("_", " ")),
                        "min_words": self.config.get("modules.writing.task2_min_words", 250),
                        "time_minutes": self.config.get("modules.writing.task2_time_minutes", 40),
                    })

        return tasks

    def start_session(self, task: dict) -> int:
        """Record the start of a writing session. Returns session_id."""
        session = LearningSession(
            module="writing",
            activity_type=task.get("task_type", "Task 2").lower().replace(" ", "_"),
            notes=task.get("question", ""),
        )
        return self.session_repo.insert(session)

    def end_session(
        self,
        session_id: int,
        duration_seconds: int,
        essay_text: str,
        score: float = 0.0,
    ) -> None:
        """Complete a writing session with essay text and score."""
        session = self.session_repo.get_by_id(session_id)
        if session:
            session.duration_seconds = duration_seconds
            session.score = score
            session.notes = f"{session.notes}\n\nESSAY:\n{essay_text[:500]}..."
            self.session_repo.update(session)

    def get_stats(self) -> dict[str, Any]:
        sessions = self.session_repo.get_by_module("writing", limit=50)
        total = len(sessions)
        total_time = sum(s.duration_seconds for s in sessions)
        avg_score = sum(s.score for s in sessions if s.score > 0)
        scored = sum(1 for s in sessions if s.score > 0)

        return {
            "essays_written": total,
            "total_minutes": total_time // 60,
            "avg_band": round(avg_score / scored, 1) if scored > 0 else 0,
            "essays_scored": scored,
        }
