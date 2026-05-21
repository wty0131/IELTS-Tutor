"""Writing editor — essay composition with word count and timer."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QSplitter,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont

from modules.writing.manager import WritingManager
from modules.writing.corrector import WritingCorrector


class WritingEditor(QWidget):
    """Full writing editor: task display, timer, essay input, submit/correct.

    When a task is loaded the editor is immediately ready — timer starts
    automatically so the user can begin writing right away.
    """

    submit_essay = Signal(dict)  # emits correction result

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = WritingManager()
        self._corrector = WritingCorrector()
        self._session_id: int | None = None
        self._elapsed_seconds = 0
        self._task: dict = {}
        self._is_paused = False

        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        self.back_btn = QPushButton("← Back to Tasks")
        toolbar.addWidget(self.back_btn)
        toolbar.addStretch()

        self.timer_label = QLabel("00:00")
        self.timer_label.setStyleSheet("font-size: 18px; font-family: Consolas;")
        toolbar.addWidget(self.timer_label)

        self.word_count_label = QLabel("Words: 0")
        toolbar.addWidget(self.word_count_label)
        layout.addLayout(toolbar)

        # Splitter: prompt + editor
        splitter = QSplitter(Qt.Vertical)

        self.prompt_label = QLabel("Select a writing task to begin")
        self.prompt_label.setWordWrap(True)
        self.prompt_label.setStyleSheet(
            "font-size: 14px; padding: 12px; background: #f5f5f5; border-radius: 4px;"
        )
        self.prompt_label.setMinimumHeight(80)
        splitter.addWidget(self.prompt_label)

        self.editor = QTextEdit()
        self.editor.setPlaceholderText("Write your essay here...")
        self.editor.setFont(QFont("Segoe UI", 14))
        self.editor.textChanged.connect(self._update_word_count)
        splitter.addWidget(self.editor)

        splitter.setSizes([100, 500])
        layout.addWidget(splitter)

        # Action buttons
        actions = QHBoxLayout()

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setEnabled(True)
        self.pause_btn.clicked.connect(self._toggle_pause)
        actions.addWidget(self.pause_btn)

        self.submit_btn = QPushButton("Submit for AI Correction")
        self.submit_btn.setEnabled(True)
        self.submit_btn.setStyleSheet(
            "QPushButton { background: #1976d2; color: white; font-weight: bold; padding: 8px 16px; }"
        )
        self.submit_btn.clicked.connect(self._submit)
        actions.addWidget(self.submit_btn)
        layout.addLayout(actions)

        # Status
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray; padding: 5px;")
        layout.addWidget(self.status_label)

    def load_task(self, task: dict) -> None:
        """Load a writing task and immediately enable writing."""
        self._task = task
        self.prompt_label.setText(
            f"[{task['task_type']}] {task['topic']}\n\n"
            f"{task['question']}\n\n"
            f"Requirements: {task['min_words']}+ words, {task['time_minutes']} minutes"
        )
        self.editor.clear()
        self._elapsed_seconds = 0
        self.timer_label.setText("00:00")
        self.word_count_label.setText("Words: 0")
        self._is_paused = False
        self.pause_btn.setText("Pause")
        self.pause_btn.setEnabled(True)
        self.submit_btn.setEnabled(True)

        # Auto-start: timer begins immediately. Session tracking is best-effort.
        self._timer.start(1000)
        self._session_id = None
        try:
            self._session_id = self._manager.start_session(self._task)
        except Exception:
            pass
        self.status_label.setText("Writing — timer started. Type your essay above.")

    def _toggle_pause(self) -> None:
        if self._is_paused:
            self._timer.start(1000)
            self._is_paused = False
            self.pause_btn.setText("Pause")
            self.status_label.setText("Writing resumed")
        else:
            self._timer.stop()
            self._is_paused = True
            self.pause_btn.setText("Resume")
            self.status_label.setText("Paused")

    def _tick(self) -> None:
        self._elapsed_seconds += 1
        m, s = divmod(self._elapsed_seconds, 60)
        self.timer_label.setText(f"{m:02d}:{s:02d}")

    def _update_word_count(self) -> None:
        text = self.editor.toPlainText()
        count = len(text.split())
        self.word_count_label.setText(f"Words: {count}")

    def _submit(self) -> None:
        self._timer.stop()
        essay = self.editor.toPlainText().strip()
        if not essay:
            self.status_label.setText("Please write something before submitting.")
            return

        self.status_label.setText("Submitting for AI correction...")
        self.submit_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)

        result = self._corrector.correct(
            essay,
            topic=self._task.get("question", ""),
            task_type=self._task.get("task_type", "Task 2"),
        )

        if self._session_id:
            try:
                self._manager.end_session(
                    self._session_id,
                    self._elapsed_seconds,
                    essay,
                    result.get("overall_band", 0.0),
                )
            except Exception:
                pass

        self.status_label.setText("Correction complete!")
        self.submit_essay.emit(result)
