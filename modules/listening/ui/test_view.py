"""IELTS-style listening test — full audio playback + comprehension questions."""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame, QScrollArea, QButtonGroup, QRadioButton,
    QLineEdit, QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QFont
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from modules.listening.manager import ListeningManager
from modules.reading.question_gen import QuestionGenerator

AUDIO_CACHE = Path(__file__).parent.parent.parent.parent / "data" / "audio"
AUDIO_CACHE.mkdir(parents=True, exist_ok=True)

# Demo passage for offline use
DEMO_PASSAGE = (
    "Climate change represents one of the most urgent challenges facing the world today. "
    "Scientists have observed that global temperatures have risen by approximately 1.1 degrees Celsius "
    "since the pre-industrial era, primarily due to increased carbon dioxide emissions from human activities. "
    "The consequences of this warming are already visible: rising sea levels threaten coastal communities, "
    "extreme weather events have become more frequent and intense, and ecosystems around the world are under "
    "unprecedented stress. "
    "Governments have responded with various policy measures. The Paris Agreement, signed in 2015, aims to "
    "limit global warming to well below 2 degrees Celsius compared to pre-industrial levels. Many countries "
    "have pledged to achieve carbon neutrality by the middle of this century. However, experts argue that "
    "current commitments are insufficient to meet the Paris goals, and more ambitious action is needed. "
    "On an individual level, people can contribute by reducing energy consumption, choosing sustainable "
    "transportation options, and supporting climate-friendly policies. The transition to a low-carbon economy "
    "also presents economic opportunities, including new jobs in renewable energy, electric vehicles, and "
    "green building technologies."
)


class ListeningTestWidget(QWidget):
    """IELTS-style listening test: listen to full audio, answer MC questions."""

    test_complete = Signal(int, int)  # score, total

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = ListeningManager()
        self._gen = QuestionGenerator()
        self._questions: list[dict] = []
        self._score = 0
        self._answered = 0
        self._audio_path: str = ""
        self._generating_audio = False

        self._player = QMediaPlayer()
        self._audio_out = QAudioOutput()
        self._player.setAudioOutput(self._audio_out)
        self._audio_out.setVolume(1.0)

        self._setup_ui()
        self._audio_ready.connect(self._on_audio_ready)
        self._audio_error.connect(self._on_audio_error)
        self._load_passages()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Title
        title = QLabel("IELTS Listening Practice")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(title)

        inst = QLabel(
            "Listen to the full audio passage once, then answer the questions. "
            "You may read the questions before listening."
        )
        inst.setWordWrap(True)
        inst.setStyleSheet("color: #555; padding: 4px 0px;")
        layout.addWidget(inst)

        # Passage selector
        sel_row = QHBoxLayout()
        sel_row.addWidget(QLabel("Passage:"))
        self.passage_combo = QComboBox()
        self.passage_combo.setMinimumWidth(400)
        sel_row.addWidget(self.passage_combo)
        sel_row.addStretch()
        layout.addLayout(sel_row)

        # Audio player section
        player_frame = QFrame()
        player_frame.setStyleSheet(
            "QFrame { background: #f5f5f5; border-radius: 8px; padding: 12px; }"
        )
        pf_layout = QVBoxLayout(player_frame)

        self.audio_title = QLabel("Select a passage above and click 'Generate Audio'")
        self.audio_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        pf_layout.addWidget(self.audio_title)

        ctrl_row = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setStyleSheet(
            "QPushButton { font-size: 14px; padding: 8px 16px; }"
        )
        self.play_btn.clicked.connect(self._toggle_play)
        self.play_btn.setEnabled(False)
        ctrl_row.addWidget(self.play_btn)

        self.stop_btn = QPushButton("■ Stop")
        self.stop_btn.clicked.connect(self._stop_audio)
        self.stop_btn.setEnabled(False)
        ctrl_row.addWidget(self.stop_btn)

        speed_label = QLabel("Speed:")
        ctrl_row.addWidget(speed_label)
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["0.75x", "1.0x", "1.25x", "1.5x"])
        self.speed_combo.setCurrentText("1.0x")
        self.speed_combo.currentTextChanged.connect(
            lambda t: self._player.setPlaybackRate(float(t.replace("x", "")))
        )
        ctrl_row.addWidget(self.speed_combo)

        ctrl_row.addStretch()

        self.gen_audio_btn = QPushButton("Generate Audio")
        self.gen_audio_btn.setStyleSheet(
            "QPushButton { background: #1976d2; color: white; padding: 6px 14px; }"
        )
        self.gen_audio_btn.clicked.connect(self._generate_audio)
        ctrl_row.addWidget(self.gen_audio_btn)

        pf_layout.addLayout(ctrl_row)

        self.audio_status = QLabel("")
        self.audio_status.setStyleSheet("color: gray; font-size: 12px;")
        pf_layout.addWidget(self.audio_status)

        layout.addWidget(player_frame)

        # Progress bar
        self.audio_progress = QProgressBar()
        self.audio_progress.setVisible(False)
        layout.addWidget(self.audio_progress)

        # Questions area (scrollable)
        self.q_scroll = QScrollArea()
        self.q_scroll.setWidgetResizable(True)
        self.q_container = QWidget()
        self.q_layout = QVBoxLayout(self.q_container)
        self.q_scroll.setWidget(self.q_container)
        self.q_scroll.setVisible(False)
        layout.addWidget(self.q_scroll)

        # Submit button
        self.submit_btn = QPushButton("Submit All Answers")
        self.submit_btn.setStyleSheet(
            "QPushButton { background: #2e7d32; color: white; font-weight: bold; "
            "padding: 10px 16px; font-size: 14px; }"
        )
        self.submit_btn.clicked.connect(self._submit_all)
        self.submit_btn.setVisible(False)
        layout.addWidget(self.submit_btn)

        # Score display
        self.score_label = QLabel()
        self.score_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.score_label.setAlignment(Qt.AlignCenter)
        self.score_label.setVisible(False)
        layout.addWidget(self.score_label)

        layout.addStretch()

    # ---- Passage management ----

    def _load_passages(self) -> None:
        """Load available passages from DB or use demo."""
        self.passage_combo.clear()
        self._passages = []

        # Try DB first
        try:
            articles = self._manager.get_articles_with_audio()
            for a in articles:
                label = f"[Band {a['ielts_band']}] {a['title'][:80]} ({a['source']})"
                self.passage_combo.addItem(label, a)
                self._passages.append(a)
        except Exception:
            pass

        # Add demo passage
        if not self._passages:
            demo = {
                "id": 0,
                "title": "Climate Change and Global Response (Demo)",
                "text": DEMO_PASSAGE,
                "source": "demo",
                "ielts_band": 7.0,
                "word_count": len(DEMO_PASSAGE.split()),
            }
            self.passage_combo.addItem(f"[Demo] {demo['title']}", demo)
            self._passages.append(demo)

    def _get_current_passage(self) -> dict:
        idx = self.passage_combo.currentIndex()
        if idx >= 0:
            return self.passage_combo.itemData(idx) or self._passages[idx]
        return self._passages[0] if self._passages else {}

    # ---- Audio generation & playback ----

    def _generate_audio(self) -> None:
        passage = self._get_current_passage()
        if not passage:
            return

        self.gen_audio_btn.setEnabled(False)
        self.audio_status.setText("Generating audio... (may take 10-30 seconds)")
        self.audio_progress.setVisible(True)
        self.audio_progress.setRange(0, 0)  # indeterminate

        threading.Thread(
            target=self._run_audio_gen,
            args=(passage,),
            daemon=True,
        ).start()

    def _run_audio_gen(self, passage: dict) -> None:
        """Run TTS generation in background thread."""
        try:
            article_id = passage.get("id", 0)
            cache_path = AUDIO_CACHE / f"listening_test_{article_id}.mp3"

            if not cache_path.exists():
                import edge_tts

                async def _gen():
                    communicate = edge_tts.Communicate(
                        passage["text"][:5000],
                        voice="en-US-AriaNeural",
                        rate="+0%",
                    )
                    await communicate.save(str(cache_path))

                asyncio.run(_gen())

            self._audio_ready.emit(str(cache_path), passage.get("title", ""))
        except ImportError:
            self._audio_error.emit(
                "edge-tts not installed. Run: pip install edge-tts"
            )
        except Exception as e:
            self._audio_error.emit(f"Audio generation failed: {e}")

    _audio_ready = Signal(str, str)
    _audio_error = Signal(str)

    def _on_audio_ready(self, path: str, title: str) -> None:
        """Handle generated audio (called via signal on main thread)."""
        self._audio_path = path
        self.audio_title.setText(f"Ready: {title}")
        self.audio_status.setText("Audio ready — click ▶ Play to begin")
        self.audio_progress.setVisible(False)
        self.play_btn.setEnabled(True)
        self.gen_audio_btn.setEnabled(True)

        # Generate questions
        passage = self._get_current_passage()
        result = self._gen.generate(passage.get("text", ""), passage.get("title", ""))
        self._load_questions(result)

    def _on_audio_error(self, msg: str) -> None:
        self.audio_status.setText(msg)
        self.audio_progress.setVisible(False)
        self.gen_audio_btn.setEnabled(True)

        # Still generate questions from text
        passage = self._get_current_passage()
        result = self._gen.generate(passage.get("text", ""), passage.get("title", ""))
        self._load_questions(result)

    def _toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
            self.play_btn.setText("▶ Play")
        elif self._audio_path:
            if self._player.mediaStatus() == QMediaPlayer.NoMedia:
                self._player.setSource(QUrl.fromLocalFile(self._audio_path))
            self._player.play()
            self.play_btn.setText("⏸ Pause")
            self.stop_btn.setEnabled(True)
            self.q_scroll.setVisible(True)
            self.submit_btn.setVisible(True)

    def _stop_audio(self) -> None:
        self._player.stop()
        self.play_btn.setText("▶ Play")
        self.stop_btn.setEnabled(False)

    # ---- Questions ----

    def _load_questions(self, question_set: dict) -> None:
        """Load MC and completion questions into the scroll area."""
        # Clear previous
        while self.q_layout.count():
            item = self.q_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._questions = []
        self._score = 0
        self._answered = 0
        self.score_label.setVisible(False)

        # Focus on MC + completion for listening (most common IELTS types)
        for key, section_title, instruction in [
            ("multiple_choice", "Multiple Choice",
             "Choose the correct letter, A, B, C or D."),
            ("sentence_completion", "Sentence Completion",
             "Complete each sentence with words from the passage."),
        ]:
            section_qs = question_set.get(key, [])
            if not section_qs:
                continue

            # Section header
            header = QFrame()
            header.setStyleSheet(
                "QFrame { background: #e3f2fd; border-radius: 6px; padding: 12px; margin-top: 8px; }"
            )
            hl = QVBoxLayout(header)
            ht = QLabel(section_title)
            ht.setFont(QFont("Segoe UI", 14, QFont.Bold))
            ht.setStyleSheet("color: #1565c0;")
            hl.addWidget(ht)
            hi = QLabel(instruction)
            hi.setWordWrap(True)
            hi.setStyleSheet("color: #555; font-size: 12px;")
            hl.addWidget(hi)
            self.q_layout.addWidget(header)

            for q in section_qs:
                q["type"] = key
                idx = len(self._questions)
                self._questions.append(q)
                qw = self._make_question_widget(q, idx)
                self.q_layout.addWidget(qw)

        self.q_scroll.setVisible(True)
        self.submit_btn.setVisible(True)

    def _make_question_widget(self, question: dict, index: int) -> QFrame:
        """Create a single question widget."""
        frame = QFrame()
        frame.setFrameStyle(QFrame.StyledPanel)
        layout = QVBoxLayout(frame)

        qlabel = QLabel(f"Q{index + 1}. {question.get('question', '')}")
        qlabel.setWordWrap(True)
        qlabel.setFont(QFont("Segoe UI", 13))
        layout.addWidget(qlabel)

        if question.get("type") == "multiple_choice":
            group = QButtonGroup(frame)
            frame._group = group
            for i, opt in enumerate(question.get("options", [])):
                rb = QRadioButton(opt)
                group.addButton(rb)
                layout.addWidget(rb)
        elif question.get("type") == "sentence_completion":
            line = QLineEdit()
            line.setPlaceholderText("Type your answer...")
            frame._input = line
            layout.addWidget(line)

        frame._qindex = index
        return frame

    def _submit_all(self) -> None:
        """Grade all questions at once."""
        self._score = 0
        self._answered = 0

        # Find question widgets by scanning layout
        q_widgets: list[QFrame] = []
        for i in range(self.q_layout.count()):
            item = self.q_layout.itemAt(i)
            w = item.widget()
            if w and hasattr(w, "_qindex"):
                q_widgets.append(w)

        for widget in q_widgets:
            idx = widget._qindex
            q = self._questions[idx]

            user_answer = ""
            if q.get("type") == "multiple_choice":
                group = getattr(widget, "_group", None)
                if group:
                    btn = group.checkedButton()
                    if btn:
                        user_answer = btn.text()
            elif q.get("type") == "sentence_completion":
                inp = getattr(widget, "_input", None)
                if inp:
                    user_answer = inp.text().strip()

            if user_answer:
                correct, _ = self._gen.check_answer(q, user_answer)
                if correct:
                    self._score += 1
                self._answered += 1

        total = len(self._questions)
        percent = round(self._score / total * 100) if total > 0 else 0
        band = self._estimate_band(percent)
        self.score_label.setText(
            f"Score: {self._score}/{total} ({percent}%) — Estimated IELTS Band: {band}"
        )
        color = "#2e7d32" if band >= 6.5 else "#f57c00" if band >= 5.5 else "#d32f2f"
        self.score_label.setStyleSheet(f"color: {color};")
        self.score_label.setVisible(True)
        self.test_complete.emit(self._score, total)

    def _estimate_band(self, percent: int) -> float:
        """Map percentage to approximate IELTS band."""
        if percent >= 90:
            return 9.0
        elif percent >= 80:
            return 8.0
        elif percent >= 70:
            return 7.0
        elif percent >= 60:
            return 6.5
        elif percent >= 50:
            return 6.0
        elif percent >= 40:
            return 5.5
        else:
            return 5.0

    def refresh_passages(self) -> None:
        """Reload passages from database (e.g. after scraping)."""
        self._load_passages()
