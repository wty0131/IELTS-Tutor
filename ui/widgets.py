"""Shared custom widgets used across modules."""
from __future__ import annotations

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class StatCard(QFrame):
    """Dashboard stat card with large number + label."""

    def __init__(self, value: str, label: str, color: str = "#1565c0", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("dashboardCard")
        layout = QVBoxLayout(self)

        val = QLabel(value)
        val.setAlignment(Qt.AlignCenter)
        val.setFont(QFont("Segoe UI", 22, QFont.Bold))
        val.setStyleSheet(f"color: {color};")
        layout.addWidget(val)

        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("color: #757575; font-size: 12px;")
        layout.addWidget(lbl)


class SectionHeader(QLabel):
    """Section header with consistent styling."""

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.setStyleSheet("padding: 8px 0px;")
