"""Reading module manager — article serving, reading sessions."""
from __future__ import annotations

import logging
from typing import Any

from core.database import get_db, ArticleRepository, LearningSessionRepository
from core.models import LearningSession
from core.config import get_config

logger = logging.getLogger(__name__)


class ReadingManager:
    """Manages articles and reading sessions."""

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.repo = ArticleRepository(self.db)
        self.session_repo = LearningSessionRepository(self.db)
        self.config = get_config()

    def get_daily_articles(self, limit: int = 10) -> list:
        """Get articles within the configured IELTS band range."""
        band_min = self.config.band_min
        band_max = self.config.band_max
        return self.repo.get_by_band_range(band_min, band_max, limit)

    def get_article(self, article_id: int) -> dict | None:
        article = self.repo.get_by_id(article_id)
        if article is None:
            return None
        return {
            "id": article.id,
            "title": article.title,
            "source": article.source,
            "text": article.clean_text,
            "word_count": article.word_count,
            "ielts_band": article.ielts_band,
            "fk_score": article.fk_score,
            "awl_density": article.awl_density,
            "topics": article.topics,
            "publish_date": article.publish_date,
        }

    def get_article_paragraphs(self, article_id: int) -> list[str]:
        """Split article text into paragraphs for rendering."""
        article = self.repo.get_by_id(article_id)
        if article is None:
            return []
        # Split on double newlines, filter empties
        paragraphs = [
            p.strip()
            for p in article.clean_text.split("\n\n")
            if len(p.strip().split()) >= 3  # skip one-liners
        ]
        return paragraphs if paragraphs else [article.clean_text]

    def start_session(self, article_id: int) -> int:
        """Record the start of a reading session. Returns session_id."""
        session = LearningSession(
            module="reading",
            activity_type="article_read",
            article_id=article_id,
        )
        return self.session_repo.insert(session)

    def end_session(self, session_id: int, duration_seconds: int, score: float = 0.0) -> None:
        session = self.session_repo.get_by_id(session_id)
        if session:
            session.duration_seconds = duration_seconds
            session.score = score
            self.session_repo.update(session)

    def get_stats(self) -> dict[str, Any]:
        sessions = self.session_repo.get_by_module("reading", limit=100)
        total_articles = len(sessions)
        total_time = sum(s.duration_seconds for s in sessions)
        total_words = 0
        for s in sessions:
            if s.article_id:
                article = self.repo.get_by_id(s.article_id)
                if article:
                    total_words += article.word_count

        return {
            "articles_read": total_articles,
            "total_minutes": total_time // 60,
            "total_words": total_words,
            "avg_wpm": round(total_words / (total_time / 60)) if total_time > 0 else 0,
        }
