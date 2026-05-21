"""Dataclass models for the application domain."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


# ---------------------------------------------------------------------------
# Article
# ---------------------------------------------------------------------------

@dataclass
class Article:
    id: int = 0
    source: str = ""
    url: str = ""
    title: str = ""
    author: str = ""
    publish_date: str = ""
    clean_text: str = ""
    word_count: int = 0
    fk_score: float = 0.0
    awl_density: float = 0.0
    ielts_band: float = 0.0
    topics: list[str] = field(default_factory=list)
    fetched_at: str = ""
    content_hash: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "url": self.url,
            "title": self.title,
            "author": self.author,
            "publish_date": self.publish_date,
            "clean_text": self.clean_text,
            "word_count": self.word_count,
            "fk_score": self.fk_score,
            "awl_density": self.awl_density,
            "ielts_band": self.ielts_band,
            "topics": json.dumps(self.topics),
            "fetched_at": self.fetched_at or datetime.now().isoformat(),
            "content_hash": self.content_hash,
        }

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> Article:
        topics = row.get("topics", "[]")
        if isinstance(topics, str):
            topics = json.loads(topics)
        return cls(
            id=row["id"],
            source=row.get("source", ""),
            url=row.get("url", ""),
            title=row.get("title", ""),
            author=row.get("author", ""),
            publish_date=row.get("publish_date", ""),
            clean_text=row.get("clean_text", ""),
            word_count=row.get("word_count", 0),
            fk_score=row.get("fk_score", 0.0),
            awl_density=row.get("awl_density", 0.0),
            ielts_band=row.get("ielts_band", 0.0),
            topics=topics,
            fetched_at=row.get("fetched_at", ""),
            content_hash=row.get("content_hash", ""),
        )


# ---------------------------------------------------------------------------
# Word
# ---------------------------------------------------------------------------

@dataclass
class Word:
    id: int = 0
    lemma: str = ""
    word_form: str = ""
    pos: str = ""
    definition_cn: str = ""
    definition_en: str = ""
    phonetic: str = ""
    awl_sublist: int = 0
    topic_tags: list[str] = field(default_factory=list)
    synonyms: list[str] = field(default_factory=list)
    collocations: list[str] = field(default_factory=list)
    created_at: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "lemma": self.lemma,
            "word_form": self.word_form,
            "pos": self.pos,
            "definition_cn": self.definition_cn,
            "definition_en": self.definition_en,
            "phonetic": self.phonetic,
            "awl_sublist": self.awl_sublist,
            "topic_tags": json.dumps(self.topic_tags),
            "synonyms": json.dumps(self.synonyms),
            "collocations": json.dumps(self.collocations),
            "created_at": self.created_at or datetime.now().isoformat(),
        }

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> Word:
        def _parse_json(val: Any) -> list[str]:
            if isinstance(val, str):
                return json.loads(val)
            if isinstance(val, list):
                return val
            return []

        return cls(
            id=row["id"],
            lemma=row.get("lemma", ""),
            word_form=row.get("word_form", ""),
            pos=row.get("pos", ""),
            definition_cn=row.get("definition_cn", ""),
            definition_en=row.get("definition_en", ""),
            phonetic=row.get("phonetic", ""),
            awl_sublist=row.get("awl_sublist", 0),
            topic_tags=_parse_json(row.get("topic_tags")),
            synonyms=_parse_json(row.get("synonyms")),
            collocations=_parse_json(row.get("collocations")),
            created_at=row.get("created_at", ""),
        )


# ---------------------------------------------------------------------------
# UserVocab – SM-2 learning state
# ---------------------------------------------------------------------------

@dataclass
class UserVocab:
    id: int = 0
    word_id: int = 0
    state: str = "new"  # new, learning, review, mastered
    ease_factor: float = 2.5
    interval_days: int = 0
    repetitions: int = 0
    next_review: str = ""
    last_review: str = ""
    correct_streak: int = 0
    total_correct: int = 0
    total_attempts: int = 0
    created_at: str = ""

    def to_row(self) -> dict[str, Any]:
        now = datetime.now().isoformat()
        return {
            "word_id": self.word_id,
            "state": self.state,
            "ease_factor": self.ease_factor,
            "interval_days": self.interval_days,
            "repetitions": self.repetitions,
            "next_review": self.next_review or now,
            "last_review": self.last_review or now,
            "correct_streak": self.correct_streak,
            "total_correct": self.total_correct,
            "total_attempts": self.total_attempts,
            "created_at": self.created_at or now,
        }

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> UserVocab:
        return cls(
            id=row["id"],
            word_id=row.get("word_id", 0),
            state=row.get("state", "new"),
            ease_factor=row.get("ease_factor", 2.5),
            interval_days=row.get("interval_days", 0),
            repetitions=row.get("repetitions", 0),
            next_review=row.get("next_review", ""),
            last_review=row.get("last_review", ""),
            correct_streak=row.get("correct_streak", 0),
            total_correct=row.get("total_correct", 0),
            total_attempts=row.get("total_attempts", 0),
            created_at=row.get("created_at", ""),
        )


# ---------------------------------------------------------------------------
# LearningSession
# ---------------------------------------------------------------------------

@dataclass
class LearningSession:
    id: int = 0
    module: str = ""
    activity_type: str = ""
    article_id: int = 0
    duration_seconds: int = 0
    score: float = 0.0
    notes: str = ""
    created_at: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "module": self.module,
            "activity_type": self.activity_type,
            "article_id": self.article_id,
            "duration_seconds": self.duration_seconds,
            "score": self.score,
            "notes": self.notes,
            "created_at": self.created_at or datetime.now().isoformat(),
        }

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> LearningSession:
        return cls(
            id=row["id"],
            module=row.get("module", ""),
            activity_type=row.get("activity_type", ""),
            article_id=row.get("article_id", 0),
            duration_seconds=row.get("duration_seconds", 0),
            score=row.get("score", 0.0),
            notes=row.get("notes", ""),
            created_at=row.get("created_at", ""),
        )


# ---------------------------------------------------------------------------
# AIReview
# ---------------------------------------------------------------------------

@dataclass
class AIReview:
    id: int = 0
    review_type: str = ""
    input_hash: str = ""
    raw_output: str = ""
    review_passed: bool = True
    issues_found: list[str] = field(default_factory=list)
    corrected_output: str = ""
    model_version: str = ""
    latency_ms: int = 0
    created_at: str = ""

    def to_row(self) -> dict[str, Any]:
        return {
            "review_type": self.review_type,
            "input_hash": self.input_hash,
            "raw_output": self.raw_output,
            "review_passed": self.review_passed,
            "issues_found": json.dumps(self.issues_found),
            "corrected_output": self.corrected_output,
            "model_version": self.model_version,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at or datetime.now().isoformat(),
        }

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> AIReview:
        issues = row.get("issues_found", "[]")
        if isinstance(issues, str):
            issues = json.loads(issues)
        return cls(
            id=row["id"],
            review_type=row.get("review_type", ""),
            input_hash=row.get("input_hash", ""),
            raw_output=row.get("raw_output", ""),
            review_passed=bool(row.get("review_passed", True)),
            issues_found=issues,
            corrected_output=row.get("corrected_output", ""),
            model_version=row.get("model_version", ""),
            latency_ms=row.get("latency_ms", 0),
            created_at=row.get("created_at", ""),
        )
