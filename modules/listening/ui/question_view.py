"""Listening question UI — IELTS-style listening questions."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QButtonGroup, QRadioButton, QFrame, QScrollArea,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class ListeningQuestionWidget(QScrollArea):
    """Container for listening comprehension questions (fill blanks, MC)."""

    quiz_complete = Signal(int, int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)

        self._title = QLabel("Listening Questions")
        self._title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self._layout.addWidget(self._title)

        self._questions: list[dict] = []
        self._score = 0
        self._answered = 0
        self._questions_layout = QVBoxLayout()
        self._layout.addLayout(self._questions_layout)

        self._result_label = QLabel()
        self._result_label.setAlignment(Qt.AlignCenter)
        self._layout.addWidget(self._result_label)

        self._layout.addStretch()

    def load_questions(self, questions: list[dict]) -> None:
        """Load a set of listening questions."""
        self._questions = questions
        self._score = 0
        self._answered = 0

        while self._questions_layout.count():
            item = self._questions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, q in enumerate(questions):
            card = QFrame()
            card.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
            clayout = QVBoxLayout(card)

            qtype = q.get("type", "fill_blank")
            clayout.addWidget(QLabel(f"Q{i+1}. {q.get('question', '')}"))

            if qtype == "fill_blank":
                inp = QLineEdit()
                inp.setPlaceholderText("Type the missing word(s)...")
                inp.returnPressed.connect(
                    lambda idx=i, text=None, w=inp: self._on_fill_blank(idx, w.text())
                )
                clayout.addWidget(inp)

            elif qtype == "multiple_choice":
                group = QButtonGroup(card)
                for opt in q.get("options", []):
                    rb = QRadioButton(opt)
                    group.addButton(rb)
                    clayout.addWidget(rb)
                submit = QPushButton("Submit")
                submit.clicked.connect(
                    lambda checked, g=group, idx=i: self._on_mc(idx, g.checkedButton().text() if g.checkedButton() else "")
                )
                clayout.addWidget(submit)

            self._questions_layout.addWidget(card)

        btn = QPushButton("Submit All Answers")
        btn.clicked.connect(self._check_all)
        btn.setStyleSheet(
            "QPushButton { background: #1976d2; color: white; font-weight: bold; padding: 10px; }"
        )
        self._layout.addWidget(btn)

    def _on_fill_blank(self, idx: int, text: str) -> None:
        q = self._questions[idx]
        correct = text.strip().lower() == q.get("answer", "").strip().lower()
        if correct:
            self._score += 1
        self._answered += 1

    def _on_mc(self, idx: int, text: str) -> None:
        if text:
            q = self._questions[idx]
            if text.strip().upper() == q.get("answer", "").strip().upper():
                self._score += 1
            self._answered += 1

    def _check_all(self) -> None:
        self._result_label.setText(
            f"Score: {self._score} / {len(self._questions)}"
        )
        self.quiz_complete.emit(self._score, len(self._questions))
