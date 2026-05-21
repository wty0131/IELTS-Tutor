"""Flashcard review widget — SRS-driven spaced repetition UI."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QProgressBar,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from modules.vocabulary.manager import VocabularyManager


class FlashcardWidget(QFrame):
    """An individual flashcard: front shows lemma, back shows definition."""

    flipped = Signal()
    rated = Signal(int)  # quality 0-5

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._data: dict = {}
        self._flipped = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setMinimumHeight(300)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Front: word
        self.word_label = QLabel()
        self.word_label.setAlignment(Qt.AlignCenter)
        self.word_label.setFont(QFont("Segoe UI", 28, QFont.Bold))
        layout.addWidget(self.word_label)

        # Back: definition + phonetic
        self.detail_label = QLabel()
        self.detail_label.setAlignment(Qt.AlignCenter)
        self.detail_label.setFont(QFont("Segoe UI", 14))
        self.detail_label.setWordWrap(True)
        self.detail_label.setVisible(False)
        layout.addWidget(self.detail_label)

        self.phonetic_label = QLabel()
        self.phonetic_label.setAlignment(Qt.AlignCenter)
        self.phonetic_label.setStyleSheet("color: gray;")
        self.phonetic_label.setVisible(False)
        layout.addWidget(self.phonetic_label)

        # Flip button
        self.flip_btn = QPushButton("Show Definition")
        self.flip_btn.clicked.connect(self._flip)
        layout.addWidget(self.flip_btn)

        # Rating buttons (visible after flip)
        self.rating_layout = QHBoxLayout()
        self.rating_btns: list[QPushButton] = []
        ratings = [
            (0, "Blackout", "#d32f2f"),
            (1, "Wrong", "#f44336"),
            (2, "Almost", "#ff9800"),
            (3, "Hard", "#ffc107"),
            (4, "Good", "#8bc34a"),
            (5, "Easy", "#4caf50"),
        ]
        for q, label, color in ratings:
            btn = QPushButton(f"{q}\n{label}")
            btn.setStyleSheet(f"background: {color}; color: white; font-weight: bold;")
            btn.setFixedSize(70, 50)
            btn.clicked.connect(lambda checked, q=q: self.rated.emit(q))
            btn.setVisible(False)
            self.rating_btns.append(btn)
            self.rating_layout.addWidget(btn)
        layout.addLayout(self.rating_layout)

    def set_card(self, data: dict) -> None:
        """Load word data onto the card."""
        self._data = data
        self._flipped = False
        self.word_label.setText(data.get("lemma", "").title())
        self.detail_label.setText(data.get("definition_cn") or data.get("definition_en", ""))
        self.phonetic_label.setText(data.get("phonetic", ""))
        self.detail_label.setVisible(False)
        self.phonetic_label.setVisible(False)
        self.flip_btn.setVisible(True)
        for btn in self.rating_btns:
            btn.setVisible(False)

    def _flip(self) -> None:
        self._flipped = True
        self.detail_label.setVisible(True)
        self.phonetic_label.setVisible(True)
        self.flip_btn.setVisible(False)
        for btn in self.rating_btns:
            btn.setVisible(True)
        self.flipped.emit()


class FlashcardReviewWidget(QWidget):
    """Full flashcard review session: cards + progress + stats."""

    review_complete = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._vm = VocabularyManager()
        self._queue: list[dict] = []
        self._index = 0
        self._reviewed = 0
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Progress
        self.progress = QProgressBar()
        layout.addWidget(self.progress)

        self.count_label = QLabel("0 / 0")
        self.count_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.count_label)

        # Card
        self.card = FlashcardWidget()
        self.card.rated.connect(self._on_rated)
        layout.addWidget(self.card)

        # Stats
        self.stats_label = QLabel()
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.stats_label.setStyleSheet("color: gray; font-size: 12px;")
        layout.addWidget(self.stats_label)

    def load_due_cards(self) -> None:
        """Load all cards due for review today."""
        self._queue = self._vm.get_due_reviews()
        self._index = 0
        self._reviewed = 0
        self.progress.setMaximum(max(len(self._queue), 1))
        self.progress.setValue(0)
        self._show_current()

    def _show_current(self) -> None:
        if self._index < len(self._queue):
            self.card.set_card(self._queue[self._index])
            self.count_label.setText(f"{self._index + 1} / {len(self._queue)}")
            self.stats_label.setText(
                f"Reviewed: {self._reviewed} | Remaining: {len(self._queue) - self._index}"
            )
        else:
            self.count_label.setText("Complete!")
            self.stats_label.setText(f"Total reviewed: {self._reviewed}")
            self.card.setVisible(False)
            self.review_complete.emit()

    def _on_rated(self, quality: int) -> None:
        """Handle user rating: persist and move to next card."""
        item = self._queue[self._index]
        self._vm.record_review(item["id"], quality)
        self._reviewed += 1
        self._index += 1
        self.progress.setValue(self._reviewed)
        self._show_current()
