"""Writing task display — shows task prompt and starts writing session."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QComboBox, QSplitter,
)
from PySide6.QtCore import Qt, Signal

from modules.writing.manager import WritingManager


class TaskViewWidget(QWidget):
    """Browse and select writing tasks (Task 1 / Task 2)."""

    task_selected = Signal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = WritingManager()
        self._setup_ui()
        self._load_tasks()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Header
        header = QHBoxLayout()
        title = QLabel("IELTS Writing Tasks")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Task 1", "Task 2"])
        self.filter_combo.currentTextChanged.connect(self._filter)
        header.addWidget(self.filter_combo)
        layout.addLayout(header)

        # Splitter: task list + detail
        splitter = QSplitter(Qt.Vertical)

        self.task_list = QListWidget()
        self.task_list.itemClicked.connect(self._on_select)
        splitter.addWidget(self.task_list)

        # Task detail panel
        detail = QWidget()
        detail_layout = QVBoxLayout(detail)
        self.question_label = QLabel("Select a task to view details")
        self.question_label.setWordWrap(True)
        self.question_label.setStyleSheet("font-size: 14px; padding: 10px;")
        detail_layout.addWidget(self.question_label)

        self.meta_label = QLabel()
        self.meta_label.setStyleSheet("color: gray; padding: 5px;")
        detail_layout.addWidget(self.meta_label)

        self.start_btn = QPushButton("Start Writing")
        self.start_btn.setEnabled(False)
        detail_layout.addWidget(self.start_btn)
        splitter.addWidget(detail)

        layout.addWidget(splitter)

    def _load_tasks(self) -> None:
        self._all_tasks = self._manager.get_task_bank()
        self._filter("All")

    def _filter(self, filter_text: str) -> None:
        self.task_list.clear()
        for task in self._all_tasks:
            if filter_text == "All" or task["task_type"] == filter_text:
                item = QListWidgetItem(
                    f"[{task['task_type']}] {task['question'][:80]}..."
                )
                item.setData(Qt.UserRole, task)
                self.task_list.addItem(item)

    def _on_select(self, item: QListWidgetItem) -> None:
        task = item.data(Qt.UserRole)
        self.question_label.setText(task["question"])
        self.meta_label.setText(
            f"Type: {task['task_type']} | "
            f"Topic: {task['topic']} | "
            f"Min words: {task['min_words']} | "
            f"Time: {task['time_minutes']} min"
        )
        self._selected_task = task
        self.start_btn.setEnabled(True)
        self.start_btn.clicked.connect(lambda: self.task_selected.emit(task))
