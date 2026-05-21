"""Application theme — QSS stylesheet and style helpers."""
from __future__ import annotations

# Light theme stylesheet
LIGHT_THEME = """
/* Global */
QMainWindow {
    background: #fafafa;
}
QWidget {
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    color: #212121;
}

/* Sidebar */
#sidebar {
    background: #1a237e;
    min-width: 200px;
    max-width: 220px;
}
#sidebar QPushButton {
    background: transparent;
    color: #c5cae9;
    border: none;
    text-align: left;
    padding: 12px 20px;
    font-size: 14px;
    border-left: 3px solid transparent;
}
#sidebar QPushButton:hover {
    background: #283593;
    color: white;
    border-left: 3px solid #42a5f5;
}
#sidebar QPushButton:checked, #sidebar QPushButton[active="true"] {
    background: #283593;
    color: white;
    border-left: 3px solid #42a5f5;
    font-weight: bold;
}
#sidebar QLabel {
    color: white;
    font-size: 18px;
    font-weight: bold;
    padding: 20px 16px 10px 16px;
}

/* Dashboard cards */
#dashboardCard {
    background: white;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 16px;
}
#dashboardCard:hover {
    border-color: #42a5f5;
    background: #f5f8ff;
}
#dashboardCard QLabel[class="card-value"] {
    font-size: 24px;
    font-weight: bold;
    color: #1565c0;
}
#dashboardCard QLabel[class="card-label"] {
    font-size: 12px;
    color: #757575;
}

/* Buttons */
QPushButton {
    padding: 8px 16px;
    border: 1px solid #bdbdbd;
    border-radius: 4px;
    background: white;
}
QPushButton:hover {
    background: #f5f5f5;
}
QPushButton:pressed {
    background: #e0e0e0;
}
QPushButton[primary="true"] {
    background: #1976d2;
    color: white;
    border-color: #1565c0;
    font-weight: bold;
}
QPushButton[primary="true"]:hover {
    background: #1565c0;
}

/* Progress bars */
QProgressBar {
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    background: #f5f5f5;
    height: 8px;
    text-align: center;
}
QProgressBar::chunk {
    background: #42a5f5;
    border-radius: 3px;
}

/* Scroll areas */
QScrollArea {
    border: none;
    background: transparent;
}

/* Lists */
QListWidget {
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    background: white;
}
QListWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #f5f5f5;
}
QListWidget::item:hover {
    background: #e3f2fd;
}
QListWidget::item:selected {
    background: #bbdefb;
    color: #1565c0;
}

/* Text edits */
QTextEdit {
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    padding: 8px;
    background: white;
}
QTextEdit:focus {
    border-color: #42a5f5;
}

/* Line edits */
QLineEdit {
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    padding: 8px 12px;
    background: white;
}
QLineEdit:focus {
    border-color: #42a5f5;
}

/* Combo boxes */
QComboBox {
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    padding: 6px 12px;
    background: white;
}

/* Status bar */
QStatusBar {
    background: #f5f5f5;
    border-top: 1px solid #e0e0e0;
    font-size: 12px;
    color: #757575;
}

/* Splitters */
QSplitter::handle {
    background: #e0e0e0;
}

/* Frames */
QFrame[class="card"] {
    background: white;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
}

/* Tooltips */
QToolTip {
    background: #333;
    color: white;
    border: none;
    padding: 4px 8px;
    font-size: 12px;
}
"""

DARK_THEME = """
QMainWindow { background: #121212; }
QWidget { color: #e0e0e0; }
/* ... dark theme can be added later ... */
"""


def apply_theme(app, theme_name: str = "light") -> None:
    """Apply QSS stylesheet to the application."""
    theme = LIGHT_THEME if theme_name == "light" else DARK_THEME
    app.setStyleSheet(theme)
