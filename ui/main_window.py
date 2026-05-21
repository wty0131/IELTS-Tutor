"""Main application window — sidebar + stacked content area."""
from __future__ import annotations

import logging

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QStackedWidget,
    QStatusBar, QLabel, QMessageBox, QPushButton,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction

from core.config import get_config
from core.database import init_db, get_db
from ui.sidebar import Sidebar
from ui.dashboard import Dashboard

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """IELTS Tutor main window."""

    def __init__(self) -> None:
        super().__init__()
        self._config = get_config()
        self.setWindowTitle(f"{self._config.app_name} v0.1.0")
        self.resize(
            self._config.get("ui.window_width", 1200),
            self._config.get("ui.window_height", 800),
        )

        try:
            init_db()
        except Exception as e:
            logger.error("DB init failed: %s", e)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.module_selected.connect(self._switch_module)
        main_layout.addWidget(self.sidebar)

        self.content = QStackedWidget()
        main_layout.addWidget(self.content)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label)

        self._init_modules()
        self._switch_module("dashboard")

    def _init_modules(self) -> None:
        self.dashboard = Dashboard()
        self.content.addWidget(self.dashboard)

        self.reading_widget = self._create_reading_module()
        self.content.addWidget(self.reading_widget)

        self.listening_widget = self._create_listening_module()
        self.content.addWidget(self.listening_widget)

        self.speaking_widget = self._create_speaking_module()
        self.content.addWidget(self.speaking_widget)

        self.writing_widget = self._create_writing_module()
        self.content.addWidget(self.writing_widget)

        self.vocab_widget = self._create_vocab_module()
        self.content.addWidget(self.vocab_widget)

    # ---- Reading ------------------------------------------------------------

    def _create_reading_module(self) -> QWidget:
        from modules.reading.ui.article_list import ArticleListWidget
        from modules.reading.ui.reader import ArticleReader
        from modules.reading.ui.questions import QuizWidget
        from PySide6.QtWidgets import QStackedWidget as QSW

        container = QWidget()
        layout = QVBoxLayout(container)

        stack = QSW()
        article_list = ArticleListWidget()
        reader = ArticleReader()
        quiz = QuizWidget()

        stack.addWidget(article_list)
        stack.addWidget(reader)
        stack.addWidget(quiz)

        article_list.article_selected.connect(lambda aid: [
            reader.load_article(aid), stack.setCurrentWidget(reader)
        ])
        reader.back_btn.clicked.connect(lambda: stack.setCurrentWidget(article_list))
        reader.quiz_btn.clicked.connect(lambda: [
            quiz.set_text(
                reader._manager.get_article(reader._article_id)["title"],
                reader._manager.get_article(reader._article_id)["text"],
            ),
            stack.setCurrentWidget(quiz),
        ])

        layout.addWidget(stack)
        return container

    # ---- Listening ----------------------------------------------------------

    def _create_listening_module(self) -> QWidget:
        from modules.listening.ui.dictation_view import DictationWidget
        from modules.listening.ui.test_view import ListeningTestWidget
        from PySide6.QtWidgets import QTabWidget

        container = QWidget()
        layout = QVBoxLayout(container)

        tabs = QTabWidget()
        self._listening_test = ListeningTestWidget()
        tabs.addTab(self._listening_test, "IELTS Listening Test")

        dictation = DictationWidget()
        tabs.addTab(dictation, "Dictation")

        layout.addWidget(tabs)
        return container

    # ---- Speaking -----------------------------------------------------------

    def _create_speaking_module(self) -> QWidget:
        from modules.speaking.ui.prompt_view import SpeakingPromptWidget
        from modules.speaking.ui.recorder_view import RecorderWidget
        from modules.speaking.ui.feedback_view import SpeakingFeedbackView
        from PySide6.QtWidgets import QSplitter
        from PySide6.QtCore import Qt as Qtc

        container = QWidget()
        layout = QVBoxLayout(container)

        splitter = QSplitter(Qtc.Vertical)
        prompt = SpeakingPromptWidget()
        splitter.addWidget(prompt)

        self._speaking_recorder = RecorderWidget()
        splitter.addWidget(self._speaking_recorder)

        layout.addWidget(splitter)

        submit_btn = QPushButton("Get AI Assessment")
        submit_btn.setStyleSheet(
            "QPushButton { background: #1976d2; color: white; font-weight: bold; padding: 10px 16px; font-size: 14px; }"
        )
        submit_btn.clicked.connect(lambda: self._assess_speaking(prompt))
        layout.addWidget(submit_btn)

        self._speaking_feedback = SpeakingFeedbackView()
        self._speaking_feedback.setVisible(False)
        layout.addWidget(self._speaking_feedback)

        prompt.start_btn.clicked.connect(lambda: [
            prompt.start_timer(),
            self._speaking_recorder.record_btn.click() if self._speaking_recorder._is_mic_available else None,
        ])

        # When transcription is ready (from mic or manual), auto-enable assessment
        self._speaking_recorder.transcription_ready.connect(
            lambda text: self.status_label.setText("Response ready for assessment")
        )

        return container

    def _assess_speaking(self, prompt) -> None:
        recorder = self._speaking_recorder
        text = recorder.get_response_text()
        if not text:
            self.status_label.setText("Please record or type your response first")
            return

        self._speaking_feedback.setVisible(True)
        self._speaking_feedback.assess_response(
            text,
            question=prompt.question_label.text(),
            part_number=prompt._part,
        )

    # ---- Writing ------------------------------------------------------------

    def _create_writing_module(self) -> QWidget:
        from modules.writing.ui.task_view import TaskViewWidget
        from modules.writing.ui.editor_view import WritingEditor
        from modules.writing.ui.feedback_view import FeedbackView
        from PySide6.QtWidgets import QStackedWidget as QSW

        container = QWidget()
        layout = QVBoxLayout(container)

        stack = QSW()
        task_view = TaskViewWidget()
        editor = WritingEditor()
        feedback = FeedbackView()

        stack.addWidget(task_view)
        stack.addWidget(editor)
        stack.addWidget(feedback)

        task_view.task_selected.connect(lambda task: [
            editor.load_task(task),
            stack.setCurrentWidget(editor),
        ])
        editor.back_btn.clicked.connect(lambda: stack.setCurrentWidget(task_view))
        editor.submit_essay.connect(lambda result: [
            feedback.show_feedback(result),
            stack.setCurrentWidget(feedback),
        ])

        layout.addWidget(stack)
        return container

    # ---- Vocabulary ---------------------------------------------------------

    def _create_vocab_module(self) -> QWidget:
        from modules.vocabulary.ui.word_list import WordListWidget
        from modules.vocabulary.ui.flashcard import FlashcardReviewWidget
        from modules.vocabulary.ui.stats_view import VocabStatsWidget
        from PySide6.QtWidgets import QTabWidget

        container = QWidget()
        layout = QVBoxLayout(container)

        tabs = QTabWidget()
        word_list = WordListWidget()
        flashcards = FlashcardReviewWidget()
        stats = VocabStatsWidget()

        tabs.addTab(word_list, "Word List")
        tabs.addTab(flashcards, "Flashcards")
        tabs.addTab(stats, "Statistics")

        tabs.currentChanged.connect(lambda idx: (
            flashcards.load_due_cards() if idx == 1 else None,
            stats.refresh() if idx == 2 else None,
        ))

        layout.addWidget(tabs)
        return container

    # ---- Module switching ---------------------------------------------------

    _module_index = {
        "dashboard": 0,
        "reading": 1,
        "listening": 2,
        "speaking": 3,
        "writing": 4,
        "vocabulary": 5,
    }

    def _switch_module(self, module_name: str) -> None:
        idx = self._module_index.get(module_name, 0)
        self.content.setCurrentIndex(idx)
        self.sidebar.set_active(module_name)

        if module_name == "dashboard":
            self.dashboard.refresh()

        self.status_label.setText(f"Module: {module_name.title()}")
