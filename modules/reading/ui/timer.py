"""Timed reading mode — countdown timer with WPM tracking."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont


class ReadingTimer(QWidget):
    """Floating/embedded countdown timer for timed reading practice."""

    timer_expired = Signal()
    finished = Signal(int, float)  # elapsed_seconds, wpm

    def __init__(self, total_minutes: int = 20, word_count: int = 0, parent=None) -> None:
        super().__init__(parent)
        self._total_seconds = total_minutes * 60
        self._remaining = self._total_seconds
        self._word_count = word_count
        self._running = False

        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Time display
        self.time_label = QLabel(self._format_time(self._remaining))
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setFont(QFont("Consolas", 36, QFont.Bold))
        layout.addWidget(self.time_label)

        # WPM estimate
        self.wpm_label = QLabel()
        self.wpm_label.setAlignment(Qt.AlignCenter)
        self.wpm_label.setStyleSheet("color: gray; font-size: 13px;")
        layout.addWidget(self.wpm_label)

        # Controls
        controls = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.start_btn.clicked.connect(self.start)
        controls.addWidget(self.start_btn)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.pause)
        self.pause_btn.setEnabled(False)
        controls.addWidget(self.pause_btn)

        self.reset_btn = QPushButton("Reset")
        self.reset_btn.clicked.connect(self.reset)
        controls.addWidget(self.reset_btn)
        layout.addLayout(controls)

        # Status
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #888;")
        layout.addWidget(self.status_label)

    def set_word_count(self, count: int) -> None:
        self._word_count = count

    def start(self) -> None:
        self._running = True
        self._timer.start(1000)  # 1-second ticks
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.status_label.setText("Reading...")

    def pause(self) -> None:
        self._running = False
        self._timer.stop()
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.status_label.setText("Paused")

    def reset(self) -> None:
        self._timer.stop()
        self._running = False
        self._remaining = self._total_seconds
        self.time_label.setText(self._format_time(self._remaining))
        self.wpm_label.setText("")
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.status_label.setText("Ready")

    def _tick(self) -> None:
        self._remaining -= 1
        self.time_label.setText(self._format_time(self._remaining))

        # Update WPM
        elapsed = self._total_seconds - self._remaining
        if elapsed > 0 and self._word_count > 0:
            wpm = round(self._word_count / (elapsed / 60))
            self.wpm_label.setText(f"~{wpm} WPM")

        # Color change when low
        if self._remaining <= 60:
            self.time_label.setStyleSheet("color: #d32f2f;")

        if self._remaining <= 0:
            self._timer.stop()
            self._running = False
            self.status_label.setText("Time's up!")
            elapsed = self._total_seconds
            wpm = round(self._word_count / (elapsed / 60)) if self._word_count > 0 else 0
            self.finished.emit(elapsed, wpm)
            self.timer_expired.emit()

    @staticmethod
    def _format_time(seconds: int) -> str:
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"
