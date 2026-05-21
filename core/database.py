"""SQLite database layer – connection, migrations, repositories."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from core.config import get_config

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

SCHEMA_VERSION = 1

CREATE_TABLES = [
    """CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source TEXT NOT NULL,
        url TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        author TEXT DEFAULT '',
        publish_date TEXT DEFAULT '',
        clean_text TEXT NOT NULL,
        word_count INTEGER DEFAULT 0,
        fk_score REAL DEFAULT 0.0,
        awl_density REAL DEFAULT 0.0,
        ielts_band REAL DEFAULT 0.0,
        topics TEXT DEFAULT '[]',
        fetched_at TEXT DEFAULT (datetime('now')),
        content_hash TEXT DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lemma TEXT NOT NULL,
        word_form TEXT DEFAULT '',
        pos TEXT DEFAULT '',
        definition_cn TEXT DEFAULT '',
        definition_en TEXT DEFAULT '',
        phonetic TEXT DEFAULT '',
        awl_sublist INTEGER DEFAULT 0,
        topic_tags TEXT DEFAULT '[]',
        synonyms TEXT DEFAULT '[]',
        collocations TEXT DEFAULT '[]',
        created_at TEXT DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS word_article (
        word_id INTEGER REFERENCES words(id),
        article_id INTEGER REFERENCES articles(id),
        sentence TEXT DEFAULT '',
        position INTEGER DEFAULT 0,
        PRIMARY KEY (word_id, article_id)
    )""",
    """CREATE TABLE IF NOT EXISTS user_vocab (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        word_id INTEGER REFERENCES words(id),
        state TEXT DEFAULT 'new',
        ease_factor REAL DEFAULT 2.5,
        interval_days INTEGER DEFAULT 0,
        repetitions INTEGER DEFAULT 0,
        next_review TEXT DEFAULT (datetime('now')),
        last_review TEXT DEFAULT (datetime('now')),
        correct_streak INTEGER DEFAULT 0,
        total_correct INTEGER DEFAULT 0,
        total_attempts INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learning_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module TEXT NOT NULL,
        activity_type TEXT DEFAULT '',
        article_id INTEGER REFERENCES articles(id),
        duration_seconds INTEGER DEFAULT 0,
        score REAL DEFAULT 0.0,
        notes TEXT DEFAULT '',
        created_at TEXT DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS ai_reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        review_type TEXT NOT NULL,
        input_hash TEXT DEFAULT '',
        raw_output TEXT DEFAULT '',
        review_passed INTEGER DEFAULT 1,
        issues_found TEXT DEFAULT '[]',
        corrected_output TEXT DEFAULT '',
        model_version TEXT DEFAULT '',
        latency_ms INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stats_cache (
        key TEXT PRIMARY KEY,
        value TEXT DEFAULT '',
        updated_at TEXT DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS schema_version (
        version INTEGER PRIMARY KEY
    )""",
]

# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

_db_connection: sqlite3.Connection | None = None


def get_db(db_path: str | None = None) -> sqlite3.Connection:
    """Get or create the singleton database connection."""
    global _db_connection
    if _db_connection is not None:
        return _db_connection

    if db_path is None:
        cfg = get_config()
        db_path = cfg.db_path

    path = Path(db_path)
    if not path.is_absolute():
        path = Path(__file__).parent.parent / path
    path.parent.mkdir(parents=True, exist_ok=True)

    _db_connection = sqlite3.connect(str(path))
    _db_connection.row_factory = sqlite3.Row
    _db_connection.execute("PRAGMA journal_mode=WAL")
    _db_connection.execute("PRAGMA foreign_keys=ON")
    return _db_connection


def close_db() -> None:
    global _db_connection
    if _db_connection is not None:
        _db_connection.close()
        _db_connection = None


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------

def init_db(db: sqlite3.Connection | None = None) -> None:
    """Run all pending migrations."""
    if db is None:
        db = get_db()

    # Run table creation
    for stmt in CREATE_TABLES:
        db.execute(stmt)

    # Check / set schema version
    cur = db.execute("SELECT MAX(version) FROM schema_version")
    row = cur.fetchone()
    current = row[0] if row and row[0] else 0

    if current < SCHEMA_VERSION:
        db.execute(
            "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
            (SCHEMA_VERSION,),
        )
        db.commit()


# ---------------------------------------------------------------------------
# Base Repository
# ---------------------------------------------------------------------------

class BaseRepository:
    """Generic CRUD helper for a model class."""

    table: str = ""
    model_class: type = object
    pk_column: str = "id"

    def __init__(self, db: sqlite3.Connection | None = None) -> None:
        self.db = db or get_db()

    def insert(self, model: Any) -> int:
        row = model.to_row()
        columns = ", ".join(row.keys())
        placeholders = ", ".join("?" for _ in row)
        sql = f"INSERT INTO {self.table} ({columns}) VALUES ({placeholders})"
        cur = self.db.execute(sql, list(row.values()))
        self.db.commit()
        return cur.lastrowid

    def get_by_id(self, pk: Any) -> Any | None:
        cur = self.db.execute(
            f"SELECT * FROM {self.table} WHERE {self.pk_column} = ?", (pk,)
        )
        row = cur.fetchone()
        return self.model_class.from_row(dict(row)) if row else None

    def get_all(self, limit: int = 100, offset: int = 0) -> list[Any]:
        cur = self.db.execute(
            f"SELECT * FROM {self.table} ORDER BY {self.pk_column} DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [self.model_class.from_row(dict(r)) for r in cur.fetchall()]

    def update(self, model: Any) -> None:
        row = model.to_row()
        row.pop(self.pk_column, None)
        sets = ", ".join(f"{k} = ?" for k in row)
        sql = f"UPDATE {self.table} SET {sets} WHERE {self.pk_column} = ?"
        self.db.execute(sql, list(row.values()) + [model.id])
        self.db.commit()

    def delete(self, pk: Any) -> None:
        self.db.execute(f"DELETE FROM {self.table} WHERE {self.pk_column} = ?", (pk,))
        self.db.commit()

    def count(self) -> int:
        cur = self.db.execute(f"SELECT COUNT(*) FROM {self.table}")
        return cur.fetchone()[0]

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.db.execute(sql, params)


# ---------------------------------------------------------------------------
# Concrete Repositories
# ---------------------------------------------------------------------------

from core.models import Article, Word, UserVocab, LearningSession, AIReview  # noqa: E402


class ArticleRepository(BaseRepository):
    table = "articles"
    model_class = Article

    def get_by_url(self, url: str) -> Article | None:
        cur = self.db.execute("SELECT * FROM articles WHERE url = ?", (url,))
        row = cur.fetchone()
        return Article.from_row(dict(row)) if row else None

    def get_by_source(self, source: str, limit: int = 50) -> list[Article]:
        cur = self.db.execute(
            "SELECT * FROM articles WHERE source = ? ORDER BY publish_date DESC LIMIT ?",
            (source, limit),
        )
        return [Article.from_row(dict(r)) for r in cur.fetchall()]

    def get_by_band_range(
        self, band_min: float, band_max: float, limit: int = 50
    ) -> list[Article]:
        cur = self.db.execute(
            "SELECT * FROM articles WHERE ielts_band BETWEEN ? AND ? "
            "ORDER BY fetched_at DESC LIMIT ?",
            (band_min, band_max, limit),
        )
        return [Article.from_row(dict(r)) for r in cur.fetchall()]


class WordRepository(BaseRepository):
    table = "words"
    model_class = Word

    def get_by_lemma(self, lemma: str) -> Word | None:
        cur = self.db.execute("SELECT * FROM words WHERE lemma = ?", (lemma.lower(),))
        row = cur.fetchone()
        return Word.from_row(dict(row)) if row else None

    def search(self, query: str, limit: int = 20) -> list[Word]:
        cur = self.db.execute(
            "SELECT * FROM words WHERE lemma LIKE ? OR definition_cn LIKE ? LIMIT ?",
            (f"%{query}%", f"%{query}%", limit),
        )
        return [Word.from_row(dict(r)) for r in cur.fetchall()]

    def get_awl_words(self, sublist: int | None = None) -> list[Word]:
        if sublist:
            cur = self.db.execute(
                "SELECT * FROM words WHERE awl_sublist = ? ORDER BY lemma", (sublist,)
            )
        else:
            cur = self.db.execute(
                "SELECT * FROM words WHERE awl_sublist > 0 ORDER BY lemma"
            )
        return [Word.from_row(dict(r)) for r in cur.fetchall()]

    def get_by_topic(self, topic: str, limit: int = 50) -> list[Word]:
        cur = self.db.execute(
            "SELECT * FROM words WHERE topic_tags LIKE ? ORDER BY lemma LIMIT ?",
            (f"%{topic}%", limit),
        )
        return [Word.from_row(dict(r)) for r in cur.fetchall()]


class UserVocabRepository(BaseRepository):
    table = "user_vocab"
    model_class = UserVocab

    def get_by_word_id(self, word_id: int) -> UserVocab | None:
        cur = self.db.execute(
            "SELECT * FROM user_vocab WHERE word_id = ?", (word_id,)
        )
        row = cur.fetchone()
        return UserVocab.from_row(dict(row)) if row else None

    def get_due_reviews(self, limit: int = 50) -> list[UserVocab]:
        from datetime import datetime

        now = datetime.now().isoformat()
        cur = self.db.execute(
            "SELECT * FROM user_vocab WHERE next_review <= ? AND state != 'mastered' "
            "ORDER BY next_review ASC LIMIT ?",
            (now, limit),
        )
        return [UserVocab.from_row(dict(r)) for r in cur.fetchall()]

    def get_counts_by_state(self) -> dict[str, int]:
        cur = self.db.execute(
            "SELECT state, COUNT(*) as cnt FROM user_vocab GROUP BY state"
        )
        return {r["state"]: r["cnt"] for r in cur.fetchall()}

    def get_stats(self) -> dict[str, Any]:
        cur = self.db.execute(
            "SELECT COUNT(*) as total, "
            "SUM(CASE WHEN state = 'mastered' THEN 1 ELSE 0 END) as mastered, "
            "AVG(ease_factor) as avg_ef, "
            "SUM(total_attempts) as total_attempts "
            "FROM user_vocab"
        )
        row = cur.fetchone()
        return dict(row) if row else {}


class LearningSessionRepository(BaseRepository):
    table = "learning_sessions"
    model_class = LearningSession

    def get_by_module(self, module: str, limit: int = 50) -> list[LearningSession]:
        cur = self.db.execute(
            "SELECT * FROM learning_sessions WHERE module = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (module, limit),
        )
        return [LearningSession.from_row(dict(r)) for r in cur.fetchall()]

    def get_total_duration(self) -> int:
        cur = self.db.execute("SELECT SUM(duration_seconds) FROM learning_sessions")
        row = cur.fetchone()
        return row[0] if row and row[0] else 0

    def get_streak_days(self) -> int:
        """Calculate consecutive days with learning activity."""
        cur = self.db.execute(
            "SELECT DISTINCT date(created_at) as study_date "
            "FROM learning_sessions ORDER BY study_date DESC"
        )
        dates = [r["study_date"] for r in cur.fetchall()]
        if not dates:
            return 0
        streak = 0
        from datetime import date, timedelta

        today = date.today().isoformat()
        expected = today
        for d in dates:
            if d == expected:
                streak += 1
                expected = (
                    date.fromisoformat(d) - timedelta(days=1)
                ).isoformat()
            elif streak == 0 and d != today:
                # First date isn't today, allow starting from yesterday
                expected = (
                    date.fromisoformat(d) - timedelta(days=1)
                ).isoformat()
                if d == expected:
                    streak += 1
            else:
                break
        return streak


class AIReviewRepository(BaseRepository):
    table = "ai_reviews"
    model_class = AIReview

    def get_by_type(self, review_type: str, limit: int = 50) -> list[AIReview]:
        cur = self.db.execute(
            "SELECT * FROM ai_reviews WHERE review_type = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (review_type, limit),
        )
        return [AIReview.from_row(dict(r)) for r in cur.fetchall()]

    def get_fail_rate(self) -> float:
        """Percentage of reviews that caught issues."""
        cur = self.db.execute(
            "SELECT "
            "CAST(SUM(CASE WHEN review_passed = 0 THEN 1 ELSE 0 END) AS REAL) / "
            "COUNT(*) as fail_rate FROM ai_reviews"
        )
        row = cur.fetchone()
        return row["fail_rate"] if row and row["fail_rate"] else 0.0
