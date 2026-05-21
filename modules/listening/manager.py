"""Listening module manager — audio content, dictation sessions, TTS."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from core.database import get_db, LearningSessionRepository, ArticleRepository
from core.models import LearningSession
from core.config import get_config

logger = logging.getLogger(__name__)

AUDIO_DIR = Path(__file__).parent.parent.parent / "data" / "audio"


class ListeningManager:
    """Manages listening content, TTS generation, and dictation exercises."""

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.session_repo = LearningSessionRepository(self.db)
        self.article_repo = ArticleRepository(self.db)
        self.config = get_config()
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    def get_articles_with_audio(self) -> list[dict[str, Any]]:
        """Get articles suitable for listening practice (within band range)."""
        band_min = self.config.band_min
        band_max = self.config.band_max
        articles = self.article_repo.get_by_band_range(band_min, band_max, limit=20)
        return [
            {
                "id": a.id,
                "title": a.title,
                "source": a.source,
                "text": a.clean_text,
                "word_count": a.word_count,
                "ielts_band": a.ielts_band,
                "has_audio": self._has_audio(a.id),
            }
            for a in articles
        ]

    def generate_audio(self, article_id: int, speed: float = 1.0) -> str | None:
        """
        Generate TTS audio for an article using Edge TTS.
        Returns path to audio file, or None if failed.
        """
        article = self.article_repo.get_by_id(article_id)
        if article is None:
            return None

        audio_path = AUDIO_DIR / f"article_{article_id}_speed_{int(speed*100)}.mp3"
        if audio_path.exists():
            return str(audio_path)

        try:
            import asyncio
            import edge_tts

            async def _gen():
                communicate = edge_tts.Communicate(
                    article.clean_text[:5000],
                    voice="en-US-AriaNeural",  # Natural American English
                    rate=f"{'+' if speed < 1 else '-'}{int(abs(1-speed)*100)}%",
                )
                await communicate.save(str(audio_path))

            asyncio.run(_gen())
            logger.info("Generated audio for article %d: %s", article_id, audio_path)
            return str(audio_path)
        except ImportError:
            logger.warning("edge-tts not installed")
            return None
        except Exception as e:
            logger.error("TTS generation failed: %s", e)
            return None

    def start_dictation_session(self, article_id: int, sentences: list[str]) -> int:
        session = LearningSession(
            module="listening",
            activity_type="dictation",
            article_id=article_id,
            notes=f"{len(sentences)} sentences",
        )
        return self.session_repo.insert(session)

    def end_dictation_session(
        self,
        session_id: int,
        total_sentences: int,
        correct_sentences: int,
        duration_seconds: int,
    ) -> None:
        session = self.session_repo.get_by_id(session_id)
        if session:
            session.duration_seconds = duration_seconds
            session.score = round(correct_sentences / total_sentences * 100, 1) if total_sentences > 0 else 0
            self.session_repo.update(session)

    def _has_audio(self, article_id: int) -> bool:
        return any(AUDIO_DIR.glob(f"article_{article_id}_speed_*.mp3"))

    def get_stats(self) -> dict[str, Any]:
        sessions = self.session_repo.get_by_module("listening", limit=50)
        total = len(sessions)
        total_time = sum(s.duration_seconds for s in sessions)
        avg_score = sum(s.score for s in sessions if s.score > 0)
        scored = sum(1 for s in sessions if s.score > 0)

        return {
            "sessions_completed": total,
            "total_minutes": total_time // 60,
            "avg_accuracy": round(avg_score / scored, 1) if scored > 0 else 0,
        }
