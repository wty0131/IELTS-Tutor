"""Home dashboard — overview of learning progress across all modules."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QGridLayout,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.config import get_config
from core.database import get_db, init_db, LearningSessionRepository
from modules.vocabulary.manager import VocabularyManager
from modules.reading.manager import ReadingManager
from modules.writing.manager import WritingManager
from modules.listening.manager import ListeningManager
from modules.speaking.manager import SpeakingManager
from ui.widgets import StatCard, SectionHeader


class Dashboard(QScrollArea):
    """Main dashboard with learning progress overview."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)

        self._vocab = VocabularyManager()
        self._reading = ReadingManager()
        self._writing = WritingManager()
        self._listening = ListeningManager()
        self._speaking = SpeakingManager()
        self._sessions = LearningSessionRepository()

        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)
        self._setup_ui()

    def _setup_ui(self) -> None:
        # Greeting
        greeting = QLabel("Learning Dashboard")
        greeting.setFont(QFont("Segoe UI", 20, QFont.Bold))
        self._layout.addWidget(greeting)

        # Streak
        self._streak_label = QLabel()
        self._streak_label.setStyleSheet("font-size: 14px; color: #1976d2; padding: 4px 0px;")
        self._layout.addWidget(self._streak_label)

        self._layout.addSpacing(8)

        # Stat cards grid
        self._cards_layout = QGridLayout()
        self._layout.addLayout(self._cards_layout)

        self._layout.addSpacing(12)

        # Quick actions
        self._layout.addWidget(SectionHeader("Quick Actions"))
        actions = QHBoxLayout()
        actions.addStretch()
        self._layout.addLayout(actions)

        self._layout.addStretch()

    def refresh(self) -> None:
        """Refresh all stats from database."""
        # Clear existing cards
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        streak = self._sessions.get_streak_days()
        total_minutes = self._sessions.get_total_duration() // 60
        self._streak_label.setText(f"Current streak: {streak} days | Total study time: {total_minutes} min")

        # Vocabulary stats
        vocab_stats = self._vocab.get_stats()
        vocab_counts = vocab_stats.get("state_counts", {})
        due = len(self._vocab.get_due_reviews())

        # Reading stats
        reading_stats = self._reading.get_stats()

        # Writing stats
        writing_stats = self._writing.get_stats()

        cards = [
            ("vocab_total", str(vocab_stats.get("vocab_total", 0)), "Vocabulary", "#1565c0"),
            ("vocab_mastered", str(vocab_counts.get("mastered", 0)), "Mastered", "#2e7d32"),
            ("vocab_due", str(due), "Due Today", "#d32f2f"),
            ("reading", str(reading_stats.get("articles_read", 0)), "Articles Read", "#6a1b9a"),
            ("writing", str(writing_stats.get("essays_written", 0)), "Essays", "#e65100"),
            ("total_time", f"{total_minutes}m", "Study Time", "#00838f"),
        ]

        for i, (key, value, label, color) in enumerate(cards):
            row, col = divmod(i, 3)
            self._cards_layout.addWidget(StatCard(value, label, color), row, col)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
