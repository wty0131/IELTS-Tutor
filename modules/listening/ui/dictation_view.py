"""Dictation mode UI — sentence-by-sentence dictation with TTS audio playback."""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QFont
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from modules.listening.dictation import DictationEngine
from modules.listening.manager import ListeningManager

AUDIO_CACHE = Path(__file__).parent.parent.parent.parent / "data" / "audio"
AUDIO_CACHE.mkdir(parents=True, exist_ok=True)

# Demo content — always available for dictation practice
DEMO_SENTENCES = [
    "Climate change has emerged as one of the most significant challenges facing global agriculture.",
    "Rising temperatures and shifting weather patterns have already begun to affect crop yields.",
    "Water scarcity represents another critical challenge for farmers around the world.",
    "The economic implications of these agricultural disruptions extend far beyond the farming sector.",
    "Governments have begun implementing policies to protect food security and support farmers.",
    "International organizations have called for coordinated global action to address these challenges.",
]

WELCOME_TEXT = (
    "<b>Welcome to Dictation Practice</b><br><br>"
    "1. Click <b>▶ Play Sentence</b> to hear audio (requires <code>pip install edge-tts</code>)<br>"
    "2. Type what you hear in the text box<br>"
    "3. Click <b>Check Answer</b> to see your score<br>"
    "4. Click <b>Next Sentence →</b> to continue<br><br>"
    "If TTS is unavailable, the sentence text will be shown for you to read."
)


class DictationWidget(QWidget):
    """Full dictation exercise: play-by-sentence, type, score."""

    dictation_complete = Signal(dict)
    _tts_ready = Signal(str, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._engine = DictationEngine()
        self._manager = ListeningManager()
        self._sentences: list[str] = []
        self._results: list[dict] = []
        self._index = 0
        self._session_id: int | None = None
        self._play_count = 0

        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._audio_output.setVolume(1.0)

        self._setup_ui()

        # Connect the thread-safe signal for TTS results
        self._tts_ready.connect(self._handle_tts_result)

        # Auto-load demo sentences so buttons work immediately
        self._sentences = list(DEMO_SENTENCES)
        self._reset_session()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.title_label = QLabel("Dictation Practice")
        self.title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(self.title_label)

        self.progress = QProgressBar()
        layout.addWidget(self.progress)

        self.count_label = QLabel()
        layout.addWidget(self.count_label)

        self.sentence_label = QLabel(WELCOME_TEXT)
        self.sentence_label.setWordWrap(True)
        self.sentence_label.setStyleSheet(
            "font-size: 16px; background: #f5f5f5; padding: 16px; border-radius: 4px;"
        )
        self.sentence_label.setMinimumHeight(60)
        layout.addWidget(self.sentence_label)

        play_row = QHBoxLayout()
        self.play_sentence_btn = QPushButton("▶ Play Sentence")
        self.play_sentence_btn.setStyleSheet(
            "QPushButton { font-size: 14px; padding: 8px 16px; }"
        )
        self.play_sentence_btn.clicked.connect(self._play_current)
        play_row.addWidget(self.play_sentence_btn)
        self.repeat_count = QLabel("Play count: 0")
        play_row.addWidget(self.repeat_count)
        play_row.addStretch()
        layout.addLayout(play_row)

        self.input_edit = QTextEdit()
        self.input_edit.setPlaceholderText("Type the sentence you hear...")
        self.input_edit.setFont(QFont("Segoe UI", 14))
        self.input_edit.setMaximumHeight(120)
        layout.addWidget(self.input_edit)

        btn_row = QHBoxLayout()
        self.submit_btn = QPushButton("Check Answer")
        self.submit_btn.clicked.connect(self._check_answer)
        self.submit_btn.setStyleSheet(
            "QPushButton { background: #1976d2; color: white; font-weight: bold; padding: 8px 16px; }"
        )
        btn_row.addWidget(self.submit_btn)

        self.skip_btn = QPushButton("Skip")
        self.skip_btn.clicked.connect(self._skip)
        btn_row.addWidget(self.skip_btn)

        self.reveal_btn = QPushButton("Reveal Answer")
        self.reveal_btn.clicked.connect(self._reveal)
        btn_row.addWidget(self.reveal_btn)
        layout.addLayout(btn_row)

        self.feedback_label = QLabel()
        self.feedback_label.setWordWrap(True)
        self.feedback_label.setStyleSheet("padding: 8px; font-size: 13px;")
        layout.addWidget(self.feedback_label)

        self.next_btn = QPushButton("Next Sentence →")
        self.next_btn.clicked.connect(self._next)
        self.next_btn.setVisible(False)
        layout.addWidget(self.next_btn)

        # Reset button
        reset_row = QHBoxLayout()
        reset_row.addStretch()
        self.reset_btn = QPushButton("↺ Restart Dictation")
        self.reset_btn.setStyleSheet("color: #1976d2;")
        self.reset_btn.clicked.connect(self._reset_session)
        reset_row.addWidget(self.reset_btn)
        layout.addLayout(reset_row)

        layout.addStretch()

    # ---- Content loading ----

    def load_sentences(self, text: str, title: str = "") -> None:
        """Load custom sentences (from article, etc.)."""
        self._sentences = self._engine.prepare_sentences(text)
        if not self._sentences:
            self._sentences = DEMO_SENTENCES
        self._reset_session()

    def load_article(self, article_id: int) -> None:
        """Load sentences from an article by ID."""
        articles = self._manager.get_articles_with_audio()
        for a in articles:
            if a["id"] == article_id:
                self.load_sentences(a["text"], a["title"])
                return
        self._sentences = DEMO_SENTENCES
        self._reset_session()

    def _reset_session(self) -> None:
        """Reset or start a new dictation session."""
        self._results = []
        self._index = 0
        self.title_label.setText("Dictation Practice")
        self.progress.setMaximum(len(self._sentences))
        self.progress.setValue(0)
        self._play_count = 0
        self.repeat_count.setText("Play count: 0")
        self._show_current()

        try:
            self._session_id = self._manager.start_dictation_session(0, self._sentences)
        except Exception:
            self._session_id = None

    # ---- Navigation ----

    def _show_current(self) -> None:
        if self._index < len(self._sentences):
            self.count_label.setText(
                f"Sentence {self._index + 1} of {len(self._sentences)}"
            )
            self.sentence_label.setText(
                "Click <b>▶ Play Sentence</b> to hear the current sentence."
            )
            self.sentence_label.setStyleSheet(
                "font-size: 16px; background: #f5f5f5; padding: 16px; border-radius: 4px;"
            )
            self.input_edit.clear()
            self.feedback_label.clear()
            self.next_btn.setVisible(False)
            self.submit_btn.setEnabled(True)
            self._play_count = 0
            self.repeat_count.setText("Play count: 0")
        else:
            self._finish()

    # ---- Playback ----

    def _play_current(self) -> None:
        if self._index >= len(self._sentences):
            return

        sentence = self._sentences[self._index]
        self._play_count += 1
        self.repeat_count.setText(f"Play count: {self._play_count}")
        self.sentence_label.setText(f"▶ Playing sentence {self._index + 1}...")
        self.play_sentence_btn.setEnabled(False)

        self._generate_and_play(sentence)

    def _generate_and_play(self, text: str) -> None:
        """Generate TTS audio for a sentence and play it (non-blocking)."""
        cache_path = AUDIO_CACHE / f"dict_{hash(text) & 0x7fffffff}.mp3"

        if cache_path.exists():
            self._do_play(str(cache_path))
            return

        # Check edge-tts availability synchronously (fast)
        try:
            import edge_tts  # noqa: F401
        except ImportError:
            self.sentence_label.setText(
                f"<b>edge-tts not installed.</b> Run: <code>pip install edge-tts</code><br><br>"
                f"Please read aloud:<br><br><span style='font-size:18px;'>{text}</span>"
            )
            self.sentence_label.setStyleSheet(
                "font-size: 14px; background: #fff3e0; padding: 16px; border-radius: 4px;"
            )
            self.play_sentence_btn.setEnabled(True)
            return

        # Generate audio in background thread to keep UI responsive
        threading.Thread(
            target=self._run_tts_gen,
            args=(text, str(cache_path)),
            daemon=True,
        ).start()

    def _run_tts_gen(self, text: str, cache_path: str) -> None:
        """Run async edge-tts generation in a background thread."""
        try:
            import edge_tts

            async def _gen():
                communicate = edge_tts.Communicate(
                    text, voice="en-US-AriaNeural", rate="+0%"
                )
                await communicate.save(cache_path)

            asyncio.run(_gen())
        except Exception:
            cache_path = ""  # signal failure

        # Signal back to main thread
        self._tts_ready.emit(text, cache_path)

    def _handle_tts_result(self, text: str, cache_path: str) -> None:
        """Handle TTS generation result on the main thread."""
        self.play_sentence_btn.setEnabled(True)

        if cache_path and Path(cache_path).exists():
            self._do_play(cache_path)
        else:
            self.sentence_label.setText(
                f"<b>TTS generation failed.</b><br><br>"
                f"Please read aloud:<br><br><span style='font-size:18px;'>{text}</span>"
            )
            self.sentence_label.setStyleSheet(
                "font-size: 14px; background: #fff3e0; padding: 16px; border-radius: 4px;"
            )

    def _do_play(self, file_path: str) -> None:
        """Play an audio file through QMediaPlayer."""
        self._player.setSource(QUrl.fromLocalFile(file_path))
        self._player.play()
        self.play_sentence_btn.setEnabled(True)

    # ---- Answer checking ----

    def _check_answer(self) -> None:
        if self._index >= len(self._sentences):
            return

        user_input = self.input_edit.toPlainText().strip()
        if not user_input:
            self.feedback_label.setText("Please type something first.")
            return

        original = self._sentences[self._index]
        result = self._engine.score_sentence(original, user_input)
        self._results.append(result)

        accuracy = result["accuracy"]
        if accuracy >= 99:
            self.feedback_label.setText(f"Perfect! ({accuracy}%)")
            self.feedback_label.setStyleSheet(
                "color: green; font-weight: bold; padding: 8px; background: #e8f5e9; border-radius: 4px;"
            )
        elif accuracy >= 80:
            self.feedback_label.setText(
                f"Good! ({accuracy}%)\nOriginal: {original}"
            )
            self.feedback_label.setStyleSheet(
                "color: #f57c00; padding: 8px; background: #fff3e0; border-radius: 4px;"
            )
        else:
            self.feedback_label.setText(
                f"Keep trying... ({accuracy}%)\nOriginal: {original}"
            )
            self.feedback_label.setStyleSheet(
                "color: #d32f2f; padding: 8px; background: #ffebee; border-radius: 4px;"
            )

        self.submit_btn.setEnabled(False)
        self.next_btn.setVisible(True)

    def _skip(self) -> None:
        if self._index < len(self._sentences):
            self._results.append({
                "accuracy": 0,
                "original": self._sentences[self._index],
                "user_input": "(skipped)",
                "errors": [],
                "word_count": len(self._sentences[self._index].split()),
                "correct_count": 0,
            })
            self._index += 1
            self.progress.setValue(self._index)
            self._show_current()

    def _reveal(self) -> None:
        if self._index < len(self._sentences):
            self.feedback_label.setText(f"Answer: {self._sentences[self._index]}")
            self.feedback_label.setStyleSheet(
                "color: #1976d2; font-style: italic; padding: 8px;"
            )

    def _next(self) -> None:
        self._index += 1
        self.progress.setValue(self._index)
        self._show_current()

    # ---- Session completion ----

    def _finish(self) -> None:
        summary = self._engine.score_session(self._results)
        self.count_label.setText(
            f"Dictation complete! Accuracy: {summary['overall_accuracy']}% | "
            f"Perfect sentences: {summary['perfect_sentences']}/{summary['sentences_completed']}"
        )
        self.sentence_label.setText(
            "<b>Great work!</b> All sentences completed.<br><br>"
            "Click <b>↺ Restart Dictation</b> to try again."
        )
        self.sentence_label.setStyleSheet(
            "font-size: 16px; background: #e8f5e9; padding: 16px; border-radius: 4px;"
        )
        self.dictation_complete.emit(summary)

        if self._session_id:
            try:
                self._manager.end_dictation_session(
                    self._session_id,
                    summary["sentences_completed"],
                    summary["perfect_sentences"],
                    0,
                )
            except Exception:
                pass
