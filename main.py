#!/usr/bin/env python3
"""IELTS Tutor — Personal English learning app targeting IELTS 6.5-7.5."""
from __future__ import annotations

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from core.config import get_config
from core.database import init_db
from ui.main_window import MainWindow
from ui.theme import apply_theme


def main() -> None:
    # High-DPI support
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("IELTS Tutor")
    app.setOrganizationName("ielts-tutor")

    # Load config & theme
    config = get_config()
    apply_theme(app, config.get("ui.theme", "light"))

    # Initialize database
    init_db()

    # Show main window
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
