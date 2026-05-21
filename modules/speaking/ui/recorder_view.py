"""Recording controls widget for speaking practice."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
)
from PySide6.QtCore import Qt, Signal

from modules.speaking.recorder import AudioRecorder, transcribe_audio


class RecorderWidget(QWidget):
    """Record, stop, and get transcription of speaking responses.

    Falls back to manual text input when PyAudio is not installed.
    """

    recording_started = Signal()
    recording_stopped = Signal(str)  # file_path
    transcription_ready = Signal(str)  # transcription text

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._recorder = AudioRecorder()
        self._file_path: str = ""
        self._is_mic_available = self._recorder.is_available
        self._setup_ui()

        # Show input method based on availability
        if not self._is_mic_available:
            self._show_manual_fallback()
        else:
            self._manual_label.setVisible(True)
            self._manual_input.setVisible(True)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.status_label = QLabel(
            "Ready — record your voice or type your response below"
        )
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("font-size: 14px; color: gray;")
        layout.addWidget(self.status_label)

        # Record indicator
        self.recording_indicator = QLabel("●")
        self.recording_indicator.setAlignment(Qt.AlignCenter)
        self.recording_indicator.setStyleSheet("color: red; font-size: 24px;")
        self.recording_indicator.setVisible(False)
        layout.addWidget(self.recording_indicator)

        # Controls row
        controls = QHBoxLayout()

        self.record_btn = QPushButton("🎤 Start Recording")
        self.record_btn.setStyleSheet(
            "QPushButton { font-size: 14px; padding: 10px 20px; background: #d32f2f; color: white; }"
        )
        self.record_btn.clicked.connect(self._toggle_recording)
        controls.addWidget(self.record_btn)

        self.transcribe_btn = QPushButton("Transcribe")
        self.transcribe_btn.setEnabled(False)
        self.transcribe_btn.clicked.connect(self._transcribe)
        controls.addWidget(self.transcribe_btn)

        layout.addLayout(controls)

        # Transcription display
        self.transcript_label = QLabel(
            "Record your speaking response, then click Transcribe."
        )
        self.transcript_label.setWordWrap(True)
        self.transcript_label.setStyleSheet(
            "background: #fafafa; padding: 12px; border-radius: 4px; font-size: 13px; min-height: 80px;"
        )
        layout.addWidget(self.transcript_label)

        # Manual text fallback (shown when mic unavailable)
        self._manual_label = QLabel("Or type your response directly:")
        self._manual_label.setStyleSheet("font-weight: bold; margin-top: 8px;")
        self._manual_label.setVisible(False)
        layout.addWidget(self._manual_label)

        self._manual_input = QTextEdit()
        self._manual_input.setPlaceholderText(
            "Type your speaking response here...\n\n"
            "Part 1: Answer in 2-3 sentences\n"
            "Part 2: Speak for 1-2 minutes worth of content\n"
            "Part 3: Provide a detailed response with examples"
        )
        self._manual_input.setFont(self.transcript_label.font())
        self._manual_input.setMaximumHeight(150)
        self._manual_input.setVisible(False)
        self._manual_input.textChanged.connect(self._on_manual_text_changed)
        layout.addWidget(self._manual_input)

    def _show_manual_fallback(self) -> None:
        """Show manual text input when microphone is unavailable."""
        self.record_btn.setEnabled(False)
        self.record_btn.setText("🎤 Microphone Unavailable")
        self.record_btn.setStyleSheet(
            "QPushButton { font-size: 14px; padding: 10px 20px; background: #999; color: white; }"
        )
        self.transcribe_btn.setEnabled(False)
        self.status_label.setText("Microphone unavailable — type your response below")
        self._manual_label.setVisible(True)
        self._manual_input.setVisible(True)
        self.transcript_label.setText(
            "Type your response in the box below, then click 'Get AI Assessment'."
        )

    def _on_manual_text_changed(self) -> None:
        text = self._manual_input.toPlainText().strip()
        if len(text) > 20:
            self.transcript_label.setText(text)
            self.transcription_ready.emit(text)

    def _toggle_recording(self) -> None:
        if not self._recorder.is_recording:
            if self._recorder.start():
                self.status_label.setText("Recording...")
                self.recording_indicator.setVisible(True)
                self.record_btn.setText("⏹ Stop Recording")
                self.recording_started.emit()
            else:
                self.status_label.setText("Microphone unavailable")
                self._show_manual_fallback()
        else:
            file_path = self._recorder.stop()
            self.recording_indicator.setVisible(False)
            self.record_btn.setText("🎤 Start Recording")
            self.transcribe_btn.setEnabled(True)

            if file_path:
                self._file_path = file_path
                self.status_label.setText("Recording saved")
                self.recording_stopped.emit(file_path)
            else:
                self.status_label.setText("Failed to save recording")

    def _transcribe(self) -> None:
        if not self._file_path:
            return

        self.status_label.setText("Transcribing... (may take 30-60 seconds)")

        text = transcribe_audio(self._file_path)
        if text:
            self.transcript_label.setText(text)
            self.status_label.setText("Transcription complete")
            self.transcription_ready.emit(text)
        else:
            self.transcript_label.setText(
                "(Transcription failed or Whisper not installed)\n"
                "Please type your response manually in the box below."
            )
            self.status_label.setText("Transcription unavailable — type your response")
            self._manual_label.setVisible(True)
            self._manual_input.setVisible(True)

    def get_response_text(self) -> str:
        """Get the response text from either transcription or manual input."""
        # Prefer manual input if visible and has content
        if self._manual_input.isVisible():
            manual = self._manual_input.toPlainText().strip()
            if len(manual) > 10:
                return manual

        # Otherwise use transcript
        text = self.transcript_label.text()
        if text and "Record your speaking" not in text and "Transcription failed" not in text:
            return text
        return ""
