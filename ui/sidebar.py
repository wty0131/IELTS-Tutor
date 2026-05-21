"""Navigation sidebar widget."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QButtonGroup
from PySide6.QtCore import Signal


class Sidebar(QWidget):
    """Navigation sidebar with module buttons."""

    module_selected = Signal(str)  # emits module name: 'dashboard', 'reading', etc.

    MODULES = [
        ("dashboard", "Dashboard", "📊"),
        ("reading", "Reading", "📖"),
        ("listening", "Listening", "🎧"),
        ("speaking", "Speaking", "🎤"),
        ("writing", "Writing", "✏️"),
        ("vocabulary", "Vocabulary", "📝"),
    ]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self._buttons: dict[str, QPushButton] = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # App title
        title = QLabel("IELTS Tutor")
        title.setObjectName("sidebarTitle")
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel("Band 6.5 – 7.5")
        subtitle.setStyleSheet("color: #7986cb; font-size: 11px; padding: 0px 16px 16px 16px;")
        layout.addWidget(subtitle)

        layout.addSpacing(8)

        # Navigation buttons
        for module_id, label, icon in self.MODULES:
            btn = QPushButton(f"  {icon}  {label}")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, m=module_id: self.module_selected.emit(m))
            self._buttons[module_id] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # Version info at bottom
        version_label = QLabel("v0.1.0")
        version_label.setStyleSheet(
            "color: #5c6bc0; font-size: 10px; padding: 12px 16px;"
        )
        layout.addWidget(version_label)

    def set_active(self, module: str) -> None:
        """Highlight the active module button."""
        for mod_id, btn in self._buttons.items():
            btn.setChecked(mod_id == module)
            btn.setProperty("active", "true" if mod_id == module else "false")
            # Force style refresh
            btn.style().unpolish(btn)
            btn.style().polish(btn)
