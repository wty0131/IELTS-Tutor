"""Word list widget — browse vocabulary by topic, search, filter."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QListWidget, QListWidgetItem, QLabel, QPushButton, QSplitter,
)
from PySide6.QtCore import Qt, Signal

from modules.vocabulary.manager import VocabularyManager
from modules.vocabulary.ui.word_detail import WordDetailPanel


class WordListWidget(QWidget):
    """Searchable, filterable word list with detail panel."""

    word_selected = Signal(int)  # word_id

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._vm = VocabularyManager()
        self._setup_ui()
        self._load_words()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search words...")
        self.search_input.textChanged.connect(self._on_search)
        search_layout.addWidget(self.search_input)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All Words",
            "AWL Only",
            "In Progress",
            "Mastered",
        ])
        self.filter_combo.currentIndexChanged.connect(self._on_filter)
        search_layout.addWidget(self.filter_combo)
        layout.addLayout(search_layout)

        # Splitter: list + detail
        splitter = QSplitter(Qt.Horizontal)

        # Word list
        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        splitter.addWidget(self.list_widget)

        # Detail panel
        self.detail_panel = WordDetailPanel()
        splitter.addWidget(self.detail_panel)

        splitter.setSizes([300, 500])
        layout.addWidget(splitter)

    def _load_words(self, query: str = "", filter_mode: str = "all") -> None:
        self.list_widget.clear()

        if query:
            words = self._vm.search(query)
        else:
            words = self._vm.word_repo.get_all(limit=200)

        for word in words:
            item = QListWidgetItem(f"{word.lemma}  {word.definition_cn}")
            item.setData(Qt.UserRole, word.id)
            if word.awl_sublist > 0:
                item.setToolTip(f"AWL Sublist {word.awl_sublist}")
            self.list_widget.addItem(item)

    def _on_search(self, text: str) -> None:
        self._load_words(query=text)

    def _on_filter(self, index: int) -> None:
        self._load_words()

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        word_id = item.data(Qt.UserRole)
        word = self._vm.word_repo.get_by_id(word_id)
        if word:
            self.detail_panel.show_word(word)
            self.word_selected.emit(word_id)
