"""Per-source news scrapers: BBC, Guardian, Nature, Economist."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from engine.scraper import BaseScraper
from engine.extractor import extract_article
from engine.difficulty import calculate_ielts_band
from core.models import Article

logger = logging.getLogger(__name__)


class NewsSource(ABC):
    """Abstract base for all news sources."""

    name: str = ""
    rss_url: str = ""
    domain: str = ""

    def __init__(self, rate_limit_seconds: float = 5.0, max_articles: int = 10, proxy: str = "") -> None:
        self.scraper = BaseScraper(
            source_name=self.name,
            rate_limit_seconds=rate_limit_seconds,
            proxy=proxy,
        )
        self.max_articles = max_articles
        self.proxy = proxy

    @abstractmethod
    def scrape(self) -> list[Article]:
        """Fetch and parse articles. Returns list of Article models."""
        ...

    def _fetch_and_extract(self, url: str, source_name: str | None = None) -> Article | None:
        """Fetch a single article URL and extract clean content."""
        source = source_name or self.name
        html = self.scraper.fetch(url)
        if not html:
            return None

        result = extract_article(html, url)
        if not result:
            return None

        diff = calculate_ielts_band(result["text"])
        content_hash = self.scraper.hash_content(result["text"])

        return Article(
            source=source,
            url=url,
            title=result["title"],
            author=result.get("author", ""),
            publish_date=result.get("date", ""),
            clean_text=result["text"],
            word_count=result["word_count"],
            fk_score=diff["fk_score"],
            awl_density=diff["awl_density"],
            ielts_band=diff["ielts_band"],
            topics=self._guess_topics(result["title"] + " " + result["text"]),
            fetched_at=datetime.now().isoformat(),
            content_hash=content_hash,
        )

    def _guess_topics(self, text: str) -> list[str]:
        """Simple keyword-based topic detection."""
        text_lower = text.lower()
        topics = []
        keywords = {
            "environment": ["climate", "environment", "pollution", "carbon", "renewable", "biodiversity", "sustainable"],
            "technology": ["ai", "artificial intelligence", "tech", "digital", "software", "algorithm", "data", "cyber"],
            "health": ["health", "medical", "disease", "hospital", "patient", "mental health", "vaccine"],
            "economy": ["economy", "economic", "inflation", "market", "trade", "gdp", "recession", "bank"],
            "politics": ["government", "election", "president", "parliament", "policy", "diplomat"],
            "science": ["research", "study", "scientist", "experiment", "discovery", "physics", "biology"],
            "education": ["education", "university", "student", "school", "academic", "curriculum"],
            "society": ["society", "culture", "community", "immigration", "gender", "inequality"],
        }
        for topic, kws in keywords.items():
            if any(kw in text_lower for kw in kws):
                topics.append(topic)
        return topics or ["general"]


# ---------------------------------------------------------------------------
# BBC News
# ---------------------------------------------------------------------------

class BBCScraper(NewsSource):
    name = "bbc"
    rss_url = "https://feeds.bbci.co.uk/news/rss.xml"
    domain = "bbc.co.uk"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []

        for entry in entries[: self.max_articles]:
            url = entry["url"]
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("BBC scraped: %s (band %.1f)", article.title[:60], article.ielts_band)

        return articles


# ---------------------------------------------------------------------------
# The Guardian
# ---------------------------------------------------------------------------

class GuardianScraper(NewsSource):
    name = "guardian"
    rss_url = "https://www.theguardian.com/international/rss"
    domain = "theguardian.com"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []

        for entry in entries[: self.max_articles]:
            url = entry["url"]
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("Guardian scraped: %s (band %.1f)", article.title[:60], article.ielts_band)

        return articles


# ---------------------------------------------------------------------------
# Nature
# ---------------------------------------------------------------------------

class NatureScraper(NewsSource):
    name = "nature"
    rss_url = "https://www.nature.com/nature.rss"
    domain = "nature.com"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []

        for entry in entries[: self.max_articles]:
            url = entry["url"]
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("Nature scraped: %s (band %.1f)", article.title[:60], article.ielts_band)

        return articles


# ---------------------------------------------------------------------------
# The Economist (paywalled — extracts what's available)
# ---------------------------------------------------------------------------

class EconomistScraper(NewsSource):
    name = "economist"
    rss_url = "https://www.economist.com/international/rss"
    domain = "economist.com"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []

        for entry in entries[: self.max_articles]:
            url = entry["url"]
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("Economist scraped: %s (band %.1f)", article.title[:60], article.ielts_band)

        return articles


# ---------------------------------------------------------------------------
# China-accessible English news (no proxy needed)
# ---------------------------------------------------------------------------

class ChinaDailyScraper(NewsSource):
    name = "chinadaily"
    rss_url = "https://www.chinadaily.com.cn/rss/world_rss.xml"
    domain = "chinadaily.com.cn"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []
        for entry in entries[: self.max_articles]:
            url = entry.get("url", "")
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("ChinaDaily scraped: %s (band %.1f)", article.title[:60], article.ielts_band)
        return articles


class GlobalTimesScraper(NewsSource):
    name = "globaltimes"
    rss_url = "https://www.globaltimes.cn/rss/index.xml"
    domain = "globaltimes.cn"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []
        for entry in entries[: self.max_articles]:
            url = entry.get("url", "")
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("GlobalTimes scraped: %s (band %.1f)", article.title[:60], article.ielts_band)
        return articles


class SixthToneScraper(NewsSource):
    name = "sixthtone"
    rss_url = "https://www.sixthtone.com/rss"
    domain = "sixthtone.com"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []
        for entry in entries[: self.max_articles]:
            url = entry.get("url", "")
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("SixthTone scraped: %s (band %.1f)", article.title[:60], article.ielts_band)
        return articles


class ShineScraper(NewsSource):
    name = "shine"
    rss_url = "https://www.shine.cn/rss"
    domain = "shine.cn"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []
        for entry in entries[: self.max_articles]:
            url = entry.get("url", "")
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("Shine scraped: %s (band %.1f)", article.title[:60], article.ielts_band)
        return articles


class SCMPScraper(NewsSource):
    name = "scmp"
    rss_url = "https://www.scmp.com/rss/91/rss.xml"
    domain = "scmp.com"

    def scrape(self) -> list[Article]:
        entries = self.scraper.fetch_rss(self.rss_url)
        articles: list[Article] = []
        for entry in entries[: self.max_articles]:
            url = entry.get("url", "")
            if not url:
                continue
            article = self._fetch_and_extract(url)
            if article:
                articles.append(article)
                logger.info("SCMP scraped: %s (band %.1f)", article.title[:60], article.ielts_band)
        return articles


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_scraper(source_name: str, **kwargs: Any) -> NewsSource:
    """Factory: returns the appropriate scraper instance by name."""
    scrapers = {
        "bbc": BBCScraper,
        "guardian": GuardianScraper,
        "nature": NatureScraper,
        "economist": EconomistScraper,
        "chinadaily": ChinaDailyScraper,
        "globaltimes": GlobalTimesScraper,
        "sixthtone": SixthToneScraper,
        "shine": ShineScraper,
        "scmp": SCMPScraper,
    }
    cls = scrapers.get(source_name.lower())
    if cls is None:
        raise ValueError(f"Unknown source: {source_name}. Available: {list(scrapers.keys())}")
    return cls(**kwargs)


def scrape_all(
    sources: dict[str, dict] | None = None,
) -> dict[str, list[Article]]:
    """
    Run all enabled sources and return articles grouped by source.
    sources dict: {source_name: {enabled: bool, rate_limit_seconds: int, max_articles: int}}
    """
    from core.config import get_config

    if sources is None:
        cfg = get_config()
        sources = cfg.scraping_sources

    results: dict[str, list[Article]] = {}

    # Read proxy from config
    proxy = cfg.get("scraping.proxy", "")

    for name, opts in sources.items():
        if not opts.get("enabled", True):
            logger.info("Skipping disabled source: %s", name)
            continue

        try:
            scraper = get_scraper(
                name,
                rate_limit_seconds=opts.get("rate_limit_seconds", 5.0),
                max_articles=opts.get("max_articles_per_fetch", 10),
                proxy=proxy,
            )
            articles = scraper.scrape()
            results[name] = articles
            logger.info("Source '%s': %d articles scraped", name, len(articles))
        except Exception as e:
            logger.error("Source '%s' failed: %s", name, e)
            results[name] = []

    return results
