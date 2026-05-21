"""Vocabulary statistics and progress visualization."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QGridLayout
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from modules.vocabulary.manager import VocabularyManager


class VocabStatsWidget(QWidget):
    """Dashboard-style statistics for vocabulary progress."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._vm = VocabularyManager()
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        title = QLabel("Vocabulary Progress")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(title)

        # Stat cards in a grid
        grid = QGridLayout()
        self._stat_labels: dict[str, QLabel] = {}

        positions = [
            (0, 0, "total", "Total Words", "0"),
            (0, 1, "new", "New", "0"),
            (1, 0, "learning", "Learning", "0"),
            (1, 1, "review", "In Review", "0"),
            (2, 0, "mastered", "Mastered", "0"),
            (2, 1, "due", "Due Today", "0"),
        ]
        for row, col, key, label_text, value in positions:
            card = QFrame()
            card.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
            card.setMinimumSize(150, 80)
            card_layout = QVBoxLayout(card)
            val = QLabel(value)
            val.setFont(QFont("Segoe UI", 20, QFont.Bold))
            val.setAlignment(Qt.AlignCenter)
            card_layout.addWidget(val)
            lbl = QLabel(label_text)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("color: gray;")
            card_layout.addWidget(lbl)
            grid.addWidget(card, row, col)
            self._stat_labels[key] = val

        layout.addLayout(grid)

        # Summary line
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet("font-size: 13px; color: #555; margin-top: 10px;")
        layout.addWidget(self.summary_label)

        layout.addStretch()

    def refresh(self) -> None:
        """Update stats from database."""
        try:
            stats = self._vm.get_stats()
            state_counts = stats.get("state_counts", {})

            total = stats.get("vocab_total", 0)
            self._stat_labels["total"].setText(str(total))
            self._stat_labels["new"].setText(str(state_counts.get("new", 0)))
            self._stat_labels["learning"].setText(str(state_counts.get("learning", 0)))
            self._stat_labels["review"].setText(str(state_counts.get("review", 0)))
            self._stat_labels["mastered"].setText(str(state_counts.get("mastered", 0)))

            # Due count
            due = len(self._vm.get_due_reviews())
            self._stat_labels["due"].setText(str(due))

            # Summary
            mastered = state_counts.get("mastered", 0)
            pct = f"{100 * mastered / total:.1f}%" if total > 0 else "0%"
            self.summary_label.setText(
                f"You have mastered {mastered} of {total} words ({pct}). "
                f"{due} words due for review today."
            )
        except Exception:
            pass  # Database not initialized yet
