"""Quiz/Question answering UI for reading comprehension — IELTS 3-type format."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QButtonGroup, QRadioButton, QLineEdit, QFrame, QScrollArea,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from modules.reading.question_gen import QuestionGenerator


class QuestionWidget(QFrame):
    """A single question card."""

    answered = Signal(int, str)  # question_index, user_answer

    def __init__(self, question: dict, index: int, parent=None) -> None:
        super().__init__(parent)
        self._question = question
        self._index = index
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        qtype = self._question.get("type", "").replace("_", " ").title()
        header = QLabel(f"Q{self._index + 1}")
        header.setFont(QFont("Segoe UI", 11, QFont.Bold))
        header.setStyleSheet("color: #1976d2;")
        layout.addWidget(header)

        qtext = QLabel(self._question.get("question", ""))
        qtext.setWordWrap(True)
        qtext.setFont(QFont("Segoe UI", 13))
        layout.addWidget(qtext)

        qtype_name = self._question.get("type", "")

        if qtype_name == "multiple_choice" and "options" in self._question:
            self._group = QButtonGroup(self)
            for opt in self._question["options"]:
                rb = QRadioButton(opt)
                self._group.addButton(rb)
                layout.addWidget(rb)
            submit = QPushButton("Submit Answer")
            submit.clicked.connect(self._on_mc_answer)
            layout.addWidget(submit)

        elif qtype_name in ("true_false_ng",):
            self._group = QButtonGroup(self)
            for opt in ["TRUE", "FALSE", "NOT GIVEN"]:
                rb = QRadioButton(opt)
                self._group.addButton(rb)
                layout.addWidget(rb)
            submit = QPushButton("Submit Answer")
            submit.clicked.connect(self._on_tfng_answer)
            layout.addWidget(submit)

        elif qtype_name == "sentence_completion":
            self._input = QLineEdit()
            self._input.setPlaceholderText("Type your answer...")
            layout.addWidget(self._input)
            self._input.returnPressed.connect(self._on_completion_answer)
            submit = QPushButton("Submit")
            submit.clicked.connect(self._on_completion_answer)
            layout.addWidget(submit)

        self._feedback = QLabel()
        self._feedback.setWordWrap(True)
        self._feedback.setVisible(False)
        layout.addWidget(self._feedback)

    def _on_mc_answer(self) -> None:
        btn = self._group.checkedButton()
        if btn:
            self.answered.emit(self._index, btn.text())
            self._show_feedback(btn.text())

    def _on_tfng_answer(self) -> None:
        btn = self._group.checkedButton()
        if btn:
            self.answered.emit(self._index, btn.text())
            self._show_feedback(btn.text())

    def _on_completion_answer(self) -> None:
        text = self._input.text().strip()
        if text:
            self.answered.emit(self._index, text)
            self._show_feedback(text)

    def _show_feedback(self, user_answer: str) -> None:
        gen = QuestionGenerator()
        correct, explanation = gen.check_answer(self._question, user_answer)
        correct_answer = self._question.get("answer", "")
        if correct:
            self._feedback.setText("Correct!")
            self._feedback.setStyleSheet(
                "color: green; font-weight: bold; padding: 8px; background: #e8f5e9; border-radius: 4px;"
            )
        else:
            self._feedback.setText(
                f"Incorrect. Correct answer: {correct_answer}\n{explanation}"
            )
            self._feedback.setStyleSheet(
                "color: red; padding: 8px; background: #ffebee; border-radius: 4px;"
            )
        self._feedback.setVisible(True)
        self.setEnabled(False)


class QuizWidget(QScrollArea):
    """Scrollable quiz container — IELTS 3-section format (TFNG, MC, Completion)."""

    quiz_complete = Signal(int, int)  # score, total

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._questions: list[dict] = []
        self._score = 0
        self._answered = 0
        self._gen = QuestionGenerator()

        self.setWidgetResizable(True)
        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)

        self._title = QLabel("Reading Comprehension Quiz")
        self._title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self._layout.addWidget(self._title)

        self._progress = QLabel()
        self._progress.setStyleSheet("color: gray;")
        self._layout.addWidget(self._progress)

        self._questions_layout = QVBoxLayout()
        self._layout.addLayout(self._questions_layout)

        self._gen_btn = QPushButton("Generate Questions (AI)")
        self._gen_btn.clicked.connect(self._generate_quiz)
        self._layout.addWidget(self._gen_btn)

        self._layout.addStretch()

    def set_text(self, title: str, text: str) -> None:
        self._article_title = title
        self._article_text = text

    def _generate_quiz(self) -> None:
        """Generate full 3-type IELTS question set."""
        result = self._gen.generate(self._article_text, self._article_title)
        self._load_questions(result)
        self._gen_btn.setVisible(False)

    def _load_questions(self, question_set: dict) -> None:
        """Load the 3-type question set with section headers."""
        self._questions = []
        self._score = 0
        self._answered = 0

        while self._questions_layout.count():
            item = self._questions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        section_defs = [
            ("True / False / Not Given", "tfng",
             "Decide if the following statements agree with the information in the passage."),
            ("Multiple Choice", "multiple_choice",
             "Choose the correct letter, A, B, C or D."),
            ("Sentence Completion", "sentence_completion",
             "Complete each sentence with words from the passage."),
        ]

        for section_title, key, instruction in section_defs:
            section_qs = question_set.get(key, [])
            if not section_qs:
                continue

            section_header = QFrame()
            section_header.setStyleSheet(
                "QFrame { background: #e3f2fd; border-radius: 6px; padding: 12px; margin-top: 8px; }"
            )
            sh_layout = QVBoxLayout(section_header)
            sh_title = QLabel(section_title)
            sh_title.setFont(QFont("Segoe UI", 14, QFont.Bold))
            sh_title.setStyleSheet("color: #1565c0;")
            sh_layout.addWidget(sh_title)
            sh_inst = QLabel(instruction)
            sh_inst.setWordWrap(True)
            sh_inst.setStyleSheet("color: #555; font-size: 12px;")
            sh_layout.addWidget(sh_inst)
            self._questions_layout.addWidget(section_header)

            for q in section_qs:
                q["type"] = key  # ensure type is set
                idx = len(self._questions)
                self._questions.append(q)
                qw = QuestionWidget(q, idx)
                qw.answered.connect(self._on_answered)
                self._questions_layout.addWidget(qw)

        self._update_progress()

    def _on_answered(self, index: int, answer: str) -> None:
        q = self._questions[index]
        gen = QuestionGenerator()
        correct, _ = gen.check_answer(q, answer)
        if correct:
            self._score += 1
        self._answered += 1
        self._update_progress()

        if self._answered >= len(self._questions):
            self.quiz_complete.emit(self._score, len(self._questions))

    def _update_progress(self) -> None:
        self._progress.setText(
            f"Answered: {self._answered}/{len(self._questions)} | Score: {self._score}"
        )
