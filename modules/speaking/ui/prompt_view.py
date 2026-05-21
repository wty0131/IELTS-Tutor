"""Speaking prompt display — question, timer, part selection."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QTextEdit,
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont

from modules.speaking.manager import SpeakingManager


class SpeakingPromptWidget(QWidget):
    """Display speaking prompt with countdown timer for each part."""

    start_recording = Signal(int, str)  # part_number, question

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = SpeakingManager()
        self._part = 1
        self._seconds_remaining = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Part selector
        selector = QHBoxLayout()
        selector.addWidget(QLabel("Speaking Part:"))
        self.part_combo = QComboBox()
        self.part_combo.addItems([
            "Part 1 — Introduction & Interview",
            "Part 2 — Individual Long Turn (Cue Card)",
            "Part 3 — Two-way Discussion",
        ])
        self.part_combo.currentIndexChanged.connect(self._change_part)
        selector.addWidget(self.part_combo)
        selector.addStretch()
        layout.addLayout(selector)

        # Prompt display
        self.topic_label = QLabel()
        self.topic_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.topic_label.setStyleSheet("color: #1976d2;")
        layout.addWidget(self.topic_label)

        self.question_label = QLabel("Click 'New Question' to get a speaking prompt")
        self.question_label.setWordWrap(True)
        self.question_label.setFont(QFont("Segoe UI", 15))
        self.question_label.setStyleSheet(
            "background: #f5f5f5; padding: 20px; border-radius: 8px; min-height: 100px;"
        )
        layout.addWidget(self.question_label)

        # Cue card bullet points (Part 2)
        self.bullet_label = QLabel()
        self.bullet_label.setWordWrap(True)
        self.bullet_label.setStyleSheet("padding: 8px; font-size: 13px;")
        self.bullet_label.setVisible(False)
        layout.addWidget(self.bullet_label)

        # Preparation timer (Part 2)
        self.prep_label = QLabel()
        self.prep_label.setAlignment(Qt.AlignCenter)
        self.prep_label.setFont(QFont("Consolas", 20, QFont.Bold))
        self.prep_label.setVisible(False)
        layout.addWidget(self.prep_label)

        # Timer
        self.timer_label = QLabel("00:00")
        self.timer_label.setAlignment(Qt.AlignCenter)
        self.timer_label.setFont(QFont("Consolas", 28, QFont.Bold))
        layout.addWidget(self.timer_label)

        # Controls
        controls = QHBoxLayout()
        self.new_question_btn = QPushButton("New Question")
        self.new_question_btn.clicked.connect(self._new_question)
        controls.addWidget(self.new_question_btn)

        self.start_btn = QPushButton("Start Speaking")
        self.start_btn.setEnabled(False)
        self.start_btn.setStyleSheet(
            "QPushButton { background: #d32f2f; color: white; font-weight: bold; padding: 8px 16px; }"
        )
        controls.addWidget(self.start_btn)
        layout.addLayout(controls)

        layout.addStretch()

    def _change_part(self, index: int) -> None:
        self._part = index + 1
        self._new_question()

    def _new_question(self) -> None:
        q = self._manager.get_random_questions(self._part)
        self.topic_label.setText(f"Topic: {q.get('topic', '')}")

        if self._part == 2:
            self.question_label.setText(q.get("cue_card", ""))
            bullets = q.get("bullet_points", [])
            self.bullet_label.setText(
                "You should say:\n" + "\n".join(f"  • {b}" for b in bullets)
            )
            self.bullet_label.setVisible(bool(bullets))

            # Show prep timer (60 seconds)
            self._prep_seconds = self._manager.config.get(
                "modules.speaking.part2_prep_seconds", 60
            )
            self.prep_label.setText(f"Preparation: {self._prep_seconds}s")
            self.prep_label.setVisible(True)
        else:
            self.question_label.setText(q.get("question", ""))
            self.bullet_label.setVisible(False)
            self.prep_label.setVisible(False)

        self.timer_label.setText("00:00")
        self._seconds_remaining = self._manager.get_time_limit(self._part)
        self._update_timer_display()
        self.start_btn.setEnabled(True)

    def _start_prep(self) -> None:
        """Start Part 2 preparation countdown."""
        if self._part != 2:
            self.start_btn.clicked.emit()
            return
        self._timer.start(1000)

    def _tick(self) -> None:
        self._seconds_remaining -= 1
        if self._seconds_remaining <= 0:
            self._timer.stop()
            self.timer_label.setText("Time's up!")
            return
        self._update_timer_display()

    def _update_timer_display(self) -> None:
        m, s = divmod(max(0, self._seconds_remaining), 60)
        self.timer_label.setText(f"{m:02d}:{s:02d}")
        if self._seconds_remaining <= 10:
            self.timer_label.setStyleSheet("color: #d32f2f;")

    def start_timer(self) -> None:
        self._seconds_remaining = self._manager.get_time_limit(self._part)
        self._update_timer_display()
        self.timer_label.setStyleSheet("")
        self._timer.start(1000)

    def stop_timer(self) -> None:
        self._timer.stop()
