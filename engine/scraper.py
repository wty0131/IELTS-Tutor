"""Base scraper with rate-limiting, retry, and polite defaults."""
from __future__ import annotations

import hashlib
import logging
import time
from collections import defaultdict
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class RateLimiter:
    """Per-domain rate limiter."""

    def __init__(self, default_delay: float = 5.0) -> None:
        self._default_delay = default_delay
        self._last_request: dict[str, float] = defaultdict(float)

    def wait(self, domain: str, custom_delay: float | None = None) -> None:
        delay = custom_delay if custom_delay is not None else self._default_delay
        elapsed = time.monotonic() - self._last_request.get(domain, 0)
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self._last_request[domain] = time.monotonic()


class BaseScraper:
    """HTTP client with rate-limiting, retries, and proper headers."""

    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def __init__(
        self,
        source_name: str,
        rate_limit_seconds: float = 5.0,
        timeout: int = 30,
        max_retries: int = 3,
        proxy: str = "",
    ) -> None:
        self.source_name = source_name
        self.rate_limiter = RateLimiter(default_delay=rate_limit_seconds)
        self.timeout = timeout
        self.proxy = proxy
        self.session = self._build_session(max_retries)

    def _build_session(self, max_retries: int) -> requests.Session:
        s = requests.Session()
        s.headers.update(self.DEFAULT_HEADERS)
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "HEAD"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        # Apply proxy if configured
        if self.proxy:
            s.proxies = {"http": self.proxy, "https": self.proxy}
            logger.info("Using proxy: %s", self.proxy)
        return s

    def fetch(self, url: str) -> str | None:
        """Fetch URL content, respecting rate limits. Returns HTML or None."""
        from urllib.parse import urlparse

        domain = urlparse(url).netloc
        self.rate_limiter.wait(domain)

        try:
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            logger.info("Fetched %s [%d bytes]", url, len(resp.text))
            return resp.text
        except requests.RequestException as e:
            logger.error("Failed to fetch %s: %s", url, e)
            return None

    def fetch_rss(self, rss_url: str) -> list[dict[str, Any]]:
        """Fetch and parse RSS/Atom feed. Returns list of entry dicts."""
        import feedparser

        try:
            feed = feedparser.parse(rss_url)
            if feed.bozo:
                logger.warning("RSS parse warning for %s: %s", rss_url, feed.bozo_exception)

            entries: list[dict[str, Any]] = []
            for entry in feed.entries:
                entries.append({
                    "title": entry.get("title", ""),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", ""),
                    "published": entry.get("published", ""),
                    "author": entry.get("author", ""),
                })
            logger.info("RSS %s: %d entries", rss_url, len(entries))
            return entries
        except Exception as e:
            logger.error("RSS fetch failed for %s: %s", rss_url, e)
            return []

    @staticmethod
    def hash_content(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
