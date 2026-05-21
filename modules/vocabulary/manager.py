"""Vocabulary manager — word CRUD, AWL import, word extraction from articles."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from core.database import get_db, WordRepository, UserVocabRepository, ArticleRepository
from core.models import Word, UserVocab

logger = logging.getLogger(__name__)


class VocabularyManager:
    """Manages the full vocabulary lifecycle."""

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.word_repo = WordRepository(self.db)
        self.vocab_repo = UserVocabRepository(self.db)

    # ---- AWL Import ----------------------------------------------------------

    def import_awl(self) -> int:
        """Import all AWL words into the words table. Returns count imported."""
        awl_path = Path(__file__).parent.parent.parent / "data" / "awl.json"
        with open(awl_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        imported = 0
        for sublist_str, words in data.get("headwords", {}).items():
            sublist = int(sublist_str)
            for lemma in words:
                existing = self.word_repo.get_by_lemma(lemma)
                if existing:
                    continue
                word = Word(
                    lemma=lemma,
                    pos="",
                    awl_sublist=sublist,
                    topic_tags=["academic"],
                )
                self.word_repo.insert(word)
                imported += 1

        logger.info("Imported %d AWL words", imported)
        return imported

    # ---- Word Management -----------------------------------------------------

    def add_word(
        self,
        lemma: str,
        definition_cn: str = "",
        definition_en: str = "",
        pos: str = "",
        phonetic: str = "",
        synonyms: list[str] | None = None,
        collocations: list[str] | None = None,
        topic_tags: list[str] | None = None,
    ) -> int:
        """Add a word and create user_vocab tracking. Returns word_id."""
        existing = self.word_repo.get_by_lemma(lemma)
        if existing:
            word_id = existing.id
        else:
            word = Word(
                lemma=lemma.lower(),
                pos=pos,
                definition_cn=definition_cn,
                definition_en=definition_en,
                phonetic=phonetic,
                synonyms=synonyms or [],
                collocations=collocations or [],
                topic_tags=topic_tags or [],
            )
            word_id = self.word_repo.insert(word)

        # Create user tracking if not exists
        uv = self.vocab_repo.get_by_word_id(word_id)
        if uv is None:
            uv = UserVocab(word_id=word_id)
            self.vocab_repo.insert(uv)

        return word_id

    def lookup(self, lemma: str) -> Word | None:
        return self.word_repo.get_by_lemma(lemma)

    def search(self, query: str) -> list[Word]:
        return self.word_repo.search(query)

    def get_words_by_topic(self, topic: str) -> list[Word]:
        return self.word_repo.get_by_topic(topic)

    def get_awl_words(self, sublist: int | None = None) -> list[Word]:
        return self.word_repo.get_awl_words(sublist)

    def get_user_vocab(self, word_id: int) -> UserVocab | None:
        return self.vocab_repo.get_by_word_id(word_id)

    # ---- Review ---------------------------------------------------------------

    def get_due_reviews(self, limit: int = 50) -> list[dict[str, Any]]:
        """Get due vocabulary items with joined word data."""
        from datetime import datetime
        now = datetime.now().isoformat()

        cur = self.db.execute(
            """SELECT uv.*, w.lemma, w.definition_cn, w.definition_en, w.phonetic
               FROM user_vocab uv JOIN words w ON uv.word_id = w.id
               WHERE uv.next_review <= ? AND uv.state != 'mastered'
               ORDER BY uv.next_review ASC LIMIT ?""",
            (now, limit),
        )
        return [dict(r) for r in cur.fetchall()]

    def record_review(self, user_vocab_id: int, quality: int) -> dict:
        """Record a review result and return the new state."""
        from modules.vocabulary.srs import process_review
        result = process_review(self.db, user_vocab_id, quality)
        return {
            "ease_factor": result.ease_factor,
            "interval_days": result.interval_days,
            "repetitions": result.repetitions,
            "next_review": result.next_review,
            "state": result.state,
        }

    # ---- Stats ----------------------------------------------------------------

    def get_stats(self) -> dict[str, Any]:
        return {
            "state_counts": self.vocab_repo.get_counts_by_state(),
            "word_total": self.word_repo.count(),
            "vocab_total": self.vocab_repo.count(),
            **self.vocab_repo.get_stats(),
        }
