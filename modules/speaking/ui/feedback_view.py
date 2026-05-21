"""Speaking feedback display — shows AI assessment for speaking."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from modules.speaking.assessor import SpeakingAssessor


class SpeakingFeedbackView(QScrollArea):
    """Scrollable feedback display for speaking assessment."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._assessor = SpeakingAssessor()
        self.setWidgetResizable(True)

        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)

        # Title
        self._title = QLabel("Speaking Feedback")
        self._title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        self._layout.addWidget(self._title)

        # Band score
        self._band_label = QLabel()
        self._band_label.setFont(QFont("Segoe UI", 28, QFont.Bold))
        self._band_label.setAlignment(Qt.AlignCenter)
        self._layout.addWidget(self._band_label)

        # Criteria scores
        self._criteria_layout = QVBoxLayout()
        self._layout.addLayout(self._criteria_layout)

        self._layout.addWidget(self._make_divider())

        # Strengths
        self._strengths_label = QLabel("Strengths")
        self._strengths_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._strengths_label)
        self._strengths_list = QVBoxLayout()
        self._layout.addLayout(self._strengths_list)

        self._layout.addWidget(self._make_divider())

        # Weaknesses
        self._weaknesses_label = QLabel("Areas to Improve")
        self._weaknesses_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._weaknesses_label)
        self._weaknesses_list = QVBoxLayout()
        self._layout.addLayout(self._weaknesses_list)

        self._layout.addWidget(self._make_divider())

        # Tips
        self._tips_label = QLabel("Improvement Tips")
        self._tips_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._tips_label)
        self._tips_list = QVBoxLayout()
        self._layout.addLayout(self._tips_list)

        self._layout.addStretch()

    def assess_response(
        self,
        transcript: str,
        question: str = "",
        topic: str = "",
        part_number: int = 2,
    ) -> None:
        """Run assessment and display results."""
        result = self._assessor.assess(transcript, question, topic, part_number)

        overall = result.get("overall_band", 0)
        if overall > 0:
            color = self._band_color(overall)
            self._band_label.setText(f"IELTS Band: {overall}")
            self._band_label.setStyleSheet(f"color: {color};")
        else:
            self._band_label.setText("(AI scoring unavailable)")
            self._band_label.setStyleSheet("color: gray;")

        # Criteria
        self._clear_layout(self._criteria_layout)
        criteria = [
            ("Fluency & Coherence", "fluency_coherence"),
            ("Lexical Resource", "lexical_resource"),
            ("Grammatical Range", "grammatical_range"),
            ("Pronunciation", "pronunciation"),
        ]
        for name, key in criteria:
            cdata = result.get(key, {})
            score = cdata.get("score", 0) if isinstance(cdata, dict) else 0
            justification = cdata.get("justification", "") if isinstance(cdata, dict) else ""
            row = QHBoxLayout()
            row.addWidget(QLabel(f"<b>{name}:</b> {score}"))
            detail = QLabel(justification)
            detail.setWordWrap(True)
            detail.setStyleSheet("color: #555; font-size: 11px;")
            row.addWidget(detail)
            self._criteria_layout.addLayout(row)

        # Strengths
        self._clear_layout(self._strengths_list)
        for s in result.get("strengths", []):
            self._strengths_list.addWidget(QLabel(f"✓ {s}"))

        # Weaknesses
        self._clear_layout(self._weaknesses_list)
        for w in result.get("weaknesses", []):
            self._weaknesses_list.addWidget(QLabel(f"• {w}"))

        # Tips
        self._clear_layout(self._tips_list)
        for t in result.get("improvement_tips", []):
            self._tips_list.addWidget(QLabel(f"→ {t}"))

    def _band_color(self, band: float) -> str:
        if band >= 7.5:
            return "#2e7d32"
        elif band >= 6.5:
            return "#f57c00"
        elif band >= 5.5:
            return "#d32f2f"
        return "gray"

    def _clear_layout(self, layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    @staticmethod
    def _make_divider() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        return line
