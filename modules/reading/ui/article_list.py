"""Daily article feed — shows available articles for reading."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QLabel, QHBoxLayout, QPushButton, QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from modules.reading.manager import ReadingManager


class ArticleListItem(QFrame):
    """A single article card in the list."""

    clicked = Signal(int)

    def __init__(self, article: dict, parent=None) -> None:
        super().__init__(parent)
        self._article = article
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setCursor(Qt.PointingHandCursor)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Title
        title = QLabel(self._article["title"])
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setWordWrap(True)
        layout.addWidget(title)

        # Meta line
        meta = QLabel(
            f"Source: {self._article['source'].upper()}  |  "
            f"Words: {self._article['word_count']}  |  "
            f"IELTS Band: {self._article['ielts_band']}  |  "
            f"Topics: {', '.join(self._article.get('topics', []))}"
        )
        meta.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(meta)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self._article["id"])
        super().mousePressEvent(event)


class ArticleListWidget(QWidget):
    """Scrollable list of daily articles, filtered by difficulty."""

    article_selected = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = ReadingManager()
        self._setup_ui()
        self._scrape_done.connect(self._on_scrape_done)
        self._scrape_error.connect(self._on_scrape_error)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Header
        header = QHBoxLayout()
        title = QLabel("Today's Articles")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        header.addWidget(title)
        header.addStretch()

        self.fetch_btn = QPushButton("Fetch New Articles")
        self.fetch_btn.setStyleSheet(
            "QPushButton { background: #e65100; color: white; font-weight: bold; padding: 6px 14px; }"
        )
        self.fetch_btn.clicked.connect(self._fetch_articles)
        header.addWidget(self.fetch_btn)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.load_articles)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        # Scraping status
        self._fetch_status = QLabel("")
        self._fetch_status.setStyleSheet("color: #1976d2; font-size: 12px; padding: 2px 0px;")
        self._fetch_status.setVisible(False)
        layout.addWidget(self._fetch_status)

        # Difficulty info
        self.band_label = QLabel()
        self.band_label.setStyleSheet("color: gray; margin-bottom: 8px;")
        layout.addWidget(self.band_label)

        # Article list
        self._list_layout = QVBoxLayout()
        layout.addLayout(self._list_layout)

        self._empty_label = QLabel(
            "No articles yet.\nClick 'Fetch New Articles' to get content."
        )
        self._empty_label.setAlignment(Qt.AlignCenter)
        self._empty_label.setStyleSheet("color: gray; font-size: 14px; padding: 40px;")
        layout.addWidget(self._empty_label)

        layout.addStretch()

    def load_articles(self) -> None:
        articles = self._manager.get_daily_articles(limit=15)
        cfg_band = f"{self._manager.config.band_min}–{self._manager.config.band_max}"
        self.band_label.setText(f"Target IELTS band: {cfg_band} | {len(articles)} articles found")

        # Clear existing items
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not articles:
            self._empty_label.setVisible(True)
            return

        self._empty_label.setVisible(False)
        for article in articles:
            card = ArticleListItem({
                "id": article.id,
                "title": article.title,
                "source": article.source,
                "word_count": article.word_count,
                "ielts_band": article.ielts_band,
                "topics": article.topics,
            })
            card.clicked.connect(self.article_selected.emit)
            self._list_layout.addWidget(card)

    def _fetch_articles(self) -> None:
        """Run the content scraper and refresh the list."""
        self.fetch_btn.setEnabled(False)
        self._fetch_status.setText("Scraping articles from news sources... (may take 1-2 minutes)")
        self._fetch_status.setVisible(True)

        import threading

        def _run():
            try:
                from engine.scheduler import ContentScheduler
                scheduler = ContentScheduler()
                result = scheduler.run_scraping()
                total = sum(r.get("accepted", 0) for r in result.values())
                errors = sum(r.get("errors", 0) for r in result.values())
                self._scrape_done.emit(total, errors)
            except Exception as e:
                self._scrape_error.emit(str(e))

        threading.Thread(target=_run, daemon=True).start()

    _scrape_done = Signal(int, int)
    _scrape_error = Signal(str)

    def _on_scrape_done(self, total: int, errors: int) -> None:
        self.fetch_btn.setEnabled(True)
        self._fetch_status.setText(f"Done! {total} new articles fetched. (Errors: {errors})")
        self.load_articles()

    def _on_scrape_error(self, msg: str) -> None:
        self.fetch_btn.setEnabled(True)
        self._fetch_status.setText(f"Scraping failed: {msg}")
        self._fetch_status.setStyleSheet("color: #d32f2f; font-size: 12px;")
