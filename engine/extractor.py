"""HTML → clean text extraction using trafilatura."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def extract_article(html: str, url: str = "") -> dict | None:
    """
    Extract clean text and metadata from raw HTML.
    Returns dict with: title, author, date, text, word_count
    Returns None if extraction fails or text is too short.
    """
    try:
        import trafilatura
    except ImportError:
        logger.warning("trafilatura not installed, falling back to BeautifulSoup")
        return _extract_with_bs4(html, url)

    try:
        doc = trafilatura.extract(
            html,
            url=url,
            output_format="json",
            with_metadata=True,
            favor_precision=True,
        )
        if not doc:
            logger.warning("trafilatura returned empty for %s", url)
            return None

        import json
        data = json.loads(doc)

        text = data.get("text", "").strip()
        if not text or len(text.split()) < 100:
            logger.info("Article too short (%d words), skipping: %s", len(text.split()), url)
            return None

        return {
            "title": data.get("title", ""),
            "author": data.get("author", ""),
            "date": data.get("date", ""),
            "text": text,
            "word_count": len(text.split()),
        }
    except Exception as e:
        logger.error("Extraction error for %s: %s", url, e)
        return _extract_with_bs4(html, url)


def _extract_with_bs4(html: str, url: str = "") -> dict | None:
    """Fallback extraction using BeautifulSoup."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")

    # Remove non-content elements
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    title = ""
    title_tag = soup.find("title")
    if title_tag:
        title = title_tag.get_text(strip=True)

    # Try article/main content first
    content = soup.find("article") or soup.find("main") or soup.find("body")
    if content:
        text = content.get_text(separator="\n", strip=True)
    else:
        text = soup.get_text(separator="\n", strip=True)

    # Clean up
    import re
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    lines = [re.sub(r"\s{3,}", "  ", line) for line in lines]
    text = "\n\n".join(lines)

    word_count = len(text.split())
    if word_count < 100:
        return None

    return {
        "title": title,
        "author": "",
        "date": "",
        "text": text,
        "word_count": word_count,
    }
