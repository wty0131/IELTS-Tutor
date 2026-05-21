"""Word detail panel — shows full word information."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFrame, QScrollArea,
    QHBoxLayout,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.models import Word
from modules.vocabulary.manager import VocabularyManager


class WordDetailPanel(QScrollArea):
    """Scrollable detail view for a single word."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._vm = VocabularyManager()
        self._word: Word | None = None

        self.setWidgetResizable(True)
        self.setMinimumWidth(300)

        container = QWidget()
        self.setWidget(container)
        self._layout = QVBoxLayout(container)

        # Word + phonetic
        self.word_title = QLabel()
        self.word_title.setFont(QFont("Segoe UI", 22, QFont.Bold))
        self.word_title.setWordWrap(True)
        self._layout.addWidget(self.word_title)

        self.phonetic_label = QLabel()
        self.phonetic_label.setStyleSheet("color: #666;")
        self._layout.addWidget(self.phonetic_label)

        # Definitions
        self.def_en_label = QLabel()
        self.def_en_label.setWordWrap(True)
        self.def_en_label.setStyleSheet("font-size: 14px;")
        self._layout.addWidget(self.def_en_label)

        self.def_cn_label = QLabel()
        self.def_cn_label.setWordWrap(True)
        self.def_cn_label.setStyleSheet("font-size: 14px; color: #333;")
        self._layout.addWidget(self.def_cn_label)

        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        self._layout.addWidget(line)

        # POS
        self.pos_label = QLabel()
        self._layout.addWidget(self.pos_label)

        # AWL
        self.awl_label = QLabel()
        self._layout.addWidget(self.awl_label)

        # Synonyms
        self.syn_label = QLabel()
        self.syn_label.setWordWrap(True)
        self._layout.addWidget(self.syn_label)

        # Collocations
        self.col_label = QLabel()
        self.col_label.setWordWrap(True)
        self._layout.addWidget(self.col_label)

        # Topics
        self.topic_label = QLabel()
        self._layout.addWidget(self.topic_label)

        # Add to vocab button
        self.add_btn = QPushButton("Add to My Vocabulary")
        self.add_btn.clicked.connect(self._add_to_vocab)
        self._layout.addWidget(self.add_btn)

        # SRS status
        self.srs_label = QLabel()
        self.srs_label.setStyleSheet("font-size: 12px; color: gray;")
        self._layout.addWidget(self.srs_label)

        self._layout.addStretch()

    def show_word(self, word: Word) -> None:
        self._word = word
        self.word_title.setText(word.lemma.title())
        self.phonetic_label.setText(f"/{word.phonetic}/" if word.phonetic else "")
        self.def_en_label.setText(word.definition_en or "")
        self.def_cn_label.setText(word.definition_cn or "")
        self.pos_label.setText(f"Part of speech: {word.pos or '—'}")
        self.awl_label.setText(
            f"AWL Sublist {word.awl_sublist}" if word.awl_sublist > 0 else "Not in AWL"
        )
        self.syn_label.setText(
            f"Synonyms: {', '.join(word.synonyms)}" if word.synonyms else ""
        )
        self.col_label.setText(
            f"Collocations: {', '.join(word.collocations)}" if word.collocations else ""
        )
        self.topic_label.setText(
            f"Topics: {', '.join(word.topic_tags)}" if word.topic_tags else ""
        )

        # Update SRS status
        uv = self._vm.get_user_vocab(word.id)
        if uv:
            self.srs_label.setText(
                f"SRS: {uv.state} | EF: {uv.ease_factor} | "
                f"Next: {uv.next_review[:10]} | "
                f"Correct: {uv.total_correct}/{uv.total_attempts}"
            )
            self.add_btn.setText("In Vocabulary ✓")
        else:
            self.srs_label.setText("Not in your vocabulary yet")
            self.add_btn.setText("Add to My Vocabulary")

    def _add_to_vocab(self) -> None:
        if self._word:
            self._vm.add_word(self._word.lemma)
            self.srs_label.setText("Added! Next review: today")
            self.add_btn.setText("In Vocabulary ✓")
