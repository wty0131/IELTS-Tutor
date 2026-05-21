"""Reading view — renders article text with click-to-lookup words."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QScrollArea, QSplitter,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextCursor

from modules.reading.manager import ReadingManager
from modules.vocabulary.manager import VocabularyManager
from modules.vocabulary.ui.word_detail import WordDetailPanel


class ArticleReader(QWidget):
    """Read an article with word-click lookup support."""

    word_clicked = Signal(str)  # emits the clicked word

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = ReadingManager()
        self._article_id: int | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        self.back_btn = QPushButton("← Back to List")
        toolbar.addWidget(self.back_btn)
        toolbar.addStretch()
        self.timer_btn = QPushButton("Start Timed Reading (20 min)")
        toolbar.addWidget(self.timer_btn)
        self.quiz_btn = QPushButton("Take Quiz")
        self.quiz_btn.setEnabled(False)
        toolbar.addWidget(self.quiz_btn)
        layout.addLayout(toolbar)

        # Splitter: reading area + word detail
        splitter = QSplitter(Qt.Horizontal)

        # Reading area
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setFont(QFont("Segoe UI", 14))
        self.text_edit.setStyleSheet("QTextEdit { padding: 20px; line-height: 1.6; }")
        self.text_edit.selectionChanged.connect(self._on_selection)
        splitter.addWidget(self.text_edit)

        # Word detail side panel
        self.detail_panel = WordDetailPanel()
        self.detail_panel.setVisible(False)
        splitter.addWidget(self.detail_panel)

        splitter.setSizes([700, 300])
        layout.addWidget(splitter)

        # Article metadata bar
        self.meta_label = QLabel()
        self.meta_label.setStyleSheet("color: gray; font-size: 12px; padding: 5px;")
        layout.addWidget(self.meta_label)

    def load_article(self, article_id: int) -> None:
        """Load and display an article by ID."""
        self._article_id = article_id
        article = self._manager.get_article(article_id)
        if article is None:
            self.text_edit.setPlainText("Article not found.")
            return

        # Render article
        title_html = f"<h1>{article['title']}</h1>"
        source_html = (
            f"<p style='color:gray;'>"
            f"Source: {article['source'].upper()} | "
            f"Words: {article['word_count']} | "
            f"IELTS Band: {article['ielts_band']}"
            f"</p><hr>"
        )
        paragraphs = self._manager.get_article_paragraphs(article_id)
        body_html = "".join(f"<p>{p}</p>" for p in paragraphs)

        self.text_edit.setHtml(title_html + source_html + body_html)
        self.text_edit.moveCursor(QTextCursor.Start)

        self.meta_label.setText(
            f"{article['title']} — {article['source'].upper()} — "
            f"{article['word_count']} words — "
            f"IELTS Band {article['ielts_band']} — "
            f"FK: {article['fk_score']} — AWL Density: {article['awl_density']:.1%}"
        )
        self.quiz_btn.setEnabled(True)

    def _on_selection(self) -> None:
        """Handle word selection for lookup."""
        cursor = self.text_edit.textCursor()
        selected_text = cursor.selectedText().strip().lower()
        if selected_text and selected_text.isalpha() and len(selected_text) >= 3:
            self.word_clicked.emit(selected_text)
            self.detail_panel.setVisible(True)
            vm = VocabularyManager()
            word = vm.lookup(selected_text)
            if word:
                self.detail_panel.show_word(word)
            else:
                # Show minimal info for unknown words
                from core.models import Word as WordModel
                w = WordModel(lemma=selected_text, definition_cn="(not in database)")
                self.detail_panel.show_word(w)
