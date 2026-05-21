"""Writing feedback display — shows AI correction and grammar issues."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QTextEdit,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class FeedbackView(QScrollArea):
    """Scrollable feedback display for writing corrections."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)

        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)

        # Title
        self._title = QLabel("Writing Feedback")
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

        # Divider
        self._layout.addWidget(self._make_divider())

        # Grammar issues
        self._grammar_label = QLabel("Grammar & Language Issues")
        self._grammar_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._grammar_label)

        self._grammar_list = QVBoxLayout()
        self._layout.addLayout(self._grammar_list)

        # Divider
        self._layout.addWidget(self._make_divider())

        # Corrections
        self._corrections_label = QLabel("Specific Corrections")
        self._corrections_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._corrections_label)

        self._corrections_list = QVBoxLayout()
        self._layout.addLayout(self._corrections_list)

        # Divider
        self._layout.addWidget(self._make_divider())

        # Model paragraph
        self._model_label = QLabel("Model Paragraph (Band 7.5+)")
        self._model_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self._layout.addWidget(self._model_label)

        self._model_text = QLabel()
        self._model_text.setWordWrap(True)
        self._model_text.setStyleSheet("background: #e8f5e9; padding: 12px; border-radius: 4px; font-size: 13px;")
        self._layout.addWidget(self._model_text)

        # General feedback
        self._feedback_label = QLabel()
        self._feedback_label.setWordWrap(True)
        self._feedback_label.setStyleSheet("font-size: 13px; color: #333; padding: 8px;")
        self._layout.addWidget(self._feedback_label)

        self._layout.addStretch()

    def show_feedback(self, result: dict) -> None:
        """Display correction results."""
        ai = result.get("ai_grading") or {}
        overall = result.get("overall_band", ai.get("overall_band", 0))

        # Band score
        if overall > 0:
            color = self._band_color(overall)
            self._band_label.setText(f"IELTS Band: {overall}")
            self._band_label.setStyleSheet(f"color: {color};")
        else:
            self._band_label.setText("(AI scoring unavailable)")
            self._band_label.setStyleSheet("color: gray;")

        # Criteria scores
        self._clear_layout(self._criteria_layout)
        criteria = [
            ("Task Achievement/Response", "task_achievement"),
            ("Coherence & Cohesion", "coherence_cohesion"),
            ("Lexical Resource", "lexical_resource"),
            ("Grammatical Range & Accuracy", "grammatical_range"),
        ]
        for name, key in criteria:
            cdata = ai.get(key, {})
            score = cdata.get("score", 0) if isinstance(cdata, dict) else 0
            justification = cdata.get("justification", "") if isinstance(cdata, dict) else ""
            row = QHBoxLayout()
            label = QLabel(f"<b>{name}:</b> {score}")
            label.setMinimumWidth(250)
            row.addWidget(label)
            detail = QLabel(justification)
            detail.setWordWrap(True)
            detail.setStyleSheet("color: #555; font-size: 12px;")
            row.addWidget(detail)
            self._criteria_layout.addLayout(row)

        # Grammar issues
        self._clear_layout(self._grammar_list)
        issues = result.get("grammar_issues", [])
        if issues:
            for issue in issues[:10]:
                msg = issue.get("message", "")
                replacements = ", ".join(issue.get("replacements", []))
                rep_text = f" → {replacements}" if replacements else ""
                self._grammar_list.addWidget(
                    QLabel(f"• {msg}{rep_text}")
                )
        else:
            self._grammar_list.addWidget(QLabel("(No grammar issues detected)"))

        # AI corrections
        self._clear_layout(self._corrections_list)
        corrections = ai.get("corrections", [])
        if corrections:
            for corr in corrections[:5]:
                if isinstance(corr, dict):
                    card = QFrame()
                    card.setFrameStyle(QFrame.StyledPanel)
                    clayout = QVBoxLayout(card)
                    clayout.addWidget(QLabel(
                        f"<span style='color:red;text-decoration:line-through;'>{corr.get('original', '')}</span>"
                    ))
                    clayout.addWidget(QLabel(
                        f"<span style='color:green;font-weight:bold;'>{corr.get('corrected', '')}</span>"
                    ))
                    clayout.addWidget(QLabel(corr.get("explanation", "")))
                    self._corrections_list.addWidget(card)
        else:
            self._corrections_list.addWidget(QLabel("(No specific corrections)"))

        # Model paragraph
        model = ai.get("model_paragraph", "")
        self._model_text.setText(model or "(Model paragraph unavailable)")

        # General feedback
        self._feedback_label.setText(ai.get("general_feedback", ""))

    def _band_color(self, band: float) -> str:
        if band >= 7.5:
            return "#2e7d32"  # green
        elif band >= 6.5:
            return "#f57c00"  # orange
        elif band >= 5.5:
            return "#d32f2f"  # red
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
