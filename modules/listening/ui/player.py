"""Audio player widget — play TTS-generated audio with speed control."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QComboBox,
)
from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class AudioPlayer(QWidget):
    """Embedded audio player with play/pause, seek, and speed control."""

    playback_started = Signal()
    playback_ended = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._player = QMediaPlayer()
        self._audio = QAudioOutput()
        self._player.setAudioOutput(self._audio)
        self._player.playbackStateChanged.connect(self._on_state_changed)
        self._current_file: str = ""

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Title
        self.title_label = QLabel("No audio loaded")
        self.title_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.title_label)

        # Controls row
        controls = QHBoxLayout()

        self.play_btn = QPushButton("▶ Play")
        self.play_btn.clicked.connect(self._toggle_play)
        controls.addWidget(self.play_btn)

        self.stop_btn = QPushButton("■ Stop")
        self.stop_btn.clicked.connect(self._stop)
        self.stop_btn.setEnabled(False)
        controls.addWidget(self.stop_btn)

        # Speed selector
        speed_label = QLabel("Speed:")
        controls.addWidget(speed_label)
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["0.75x", "1.0x", "1.25x", "1.5x"])
        self.speed_combo.setCurrentText("1.0x")
        self.speed_combo.currentTextChanged.connect(self._change_speed)
        controls.addWidget(self.speed_combo)

        controls.addStretch()
        layout.addLayout(controls)

        # Position slider
        self.pos_slider = QSlider(Qt.Horizontal)
        self.pos_slider.setEnabled(False)
        self.pos_slider.sliderMoved.connect(self._seek)
        layout.addWidget(self.pos_slider)

        # Time display
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.time_label)

        # Status
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self.status_label)

    def load_file(self, file_path: str, title: str = "") -> None:
        """Load an audio file for playback."""
        self._current_file = file_path
        self._player.setSource(QUrl.fromLocalFile(file_path))
        self.title_label.setText(title or "Audio loaded")
        self.status_label.setText("Ready to play")
        self.play_btn.setEnabled(True)
        self.pos_slider.setEnabled(True)

    def _toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
            self.play_btn.setText("▶ Play")
        else:
            self._player.play()
            self.play_btn.setText("⏸ Pause")
            self.stop_btn.setEnabled(True)
            self.playback_started.emit()

    def _stop(self) -> None:
        self._player.stop()
        self.play_btn.setText("▶ Play")
        self.stop_btn.setEnabled(False)

    def _seek(self, position: int) -> None:
        self._player.setPosition(position)

    def _change_speed(self, speed_text: str) -> None:
        try:
            rate = float(speed_text.replace("x", ""))
            self._player.setPlaybackRate(rate)
        except ValueError:
            pass

    def _on_state_changed(self, state) -> None:
        if state == QMediaPlayer.StoppedState:
            self.play_btn.setText("▶ Play")
            self.stop_btn.setEnabled(False)
            self.playback_ended.emit()

    def set_speed(self, speed: float) -> None:
        """Set playback speed programmatically."""
        text = f"{speed}x"
        if text in [self.speed_combo.itemText(i) for i in range(self.speed_combo.count())]:
            self.speed_combo.setCurrentText(text)
