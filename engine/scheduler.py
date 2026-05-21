"""Content fetching scheduler — orchestrates scraping + filtering + storage."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from core.database import get_db, ArticleRepository
from core.config import get_config
from engine.sources import scrape_all
from engine.difficulty import calculate_ielts_band

logger = logging.getLogger(__name__)


class ContentScheduler:
    """Orchestrates the full pipeline: scrape → filter → store."""

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.repo = ArticleRepository(self.db)
        self.config = get_config()

    def run(self) -> dict[str, Any]:
        """
        Execute full scraping pipeline:
        1. Scrape all enabled sources
        2. Filter by IELTS band range (6.5-7.5)
        3. Deduplicate by content hash
        4. Store new articles to database
        5. Return summary statistics
        """
        band_min = self.config.band_min
        band_max = self.config.band_max
        summary: dict[str, Any] = {
            "run_at": datetime.now().isoformat(),
            "sources": {},
            "total_fetched": 0,
            "total_accepted": 0,
            "total_skipped_band": 0,
            "total_skipped_duplicate": 0,
            "total_errors": 0,
        }

        all_results = scrape_all()

        for source_name, articles in all_results.items():
            source_summary = {
                "fetched": len(articles),
                "accepted": 0,
                "skipped_band": 0,
                "skipped_duplicate": 0,
            }
            summary["total_fetched"] += len(articles)

            for article in articles:
                # Filter by difficulty band
                if article.ielts_band < band_min or article.ielts_band > band_max:
                    source_summary["skipped_band"] += 1
                    summary["total_skipped_band"] += 1
                    logger.debug(
                        "Skipping (band %.1f outside %.1f-%.1f): %s",
                        article.ielts_band, band_min, band_max, article.title[:60],
                    )
                    continue

                # Deduplicate by content hash
                existing = self.repo.get_by_url(article.url)
                if existing:
                    source_summary["skipped_duplicate"] += 1
                    summary["total_skipped_duplicate"] += 1
                    continue

                # Store
                try:
                    self.repo.insert(article)
                    source_summary["accepted"] += 1
                    summary["total_accepted"] += 1
                except Exception as e:
                    logger.error("Failed to insert article: %s", e)
                    summary["total_errors"] += 1

            summary["sources"][source_name] = source_summary

        logger.info(
            "Scheduler run complete: fetched=%d accepted=%d (band=%d dup=%d err=%d)",
            summary["total_fetched"],
            summary["total_accepted"],
            summary["total_skipped_band"],
            summary["total_skipped_duplicate"],
            summary["total_errors"],
        )

        return summary

    def get_daily_articles(self, limit: int = 10) -> list:
        """Get today's articles within the configured band range."""
        band_min = self.config.band_min
        band_max = self.config.band_max
        return self.repo.get_by_band_range(band_min, band_max, limit)


def run_scraping() -> dict[str, Any]:
    """Convenience function: run scheduler and return summary."""
    scheduler = ContentScheduler()
    return scheduler.run()
