from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

NEWSAPI_HEADLINES_URL = "https://newsapi.org/v2/top-headlines"
NEWSAPI_EVERYTHING_URL = "https://newsapi.org/v2/everything"

# Keywords that indicate higher severity
_HIGH_SEVERITY_KEYWORDS = {
    "attack", "bombing", "explosion", "killed", "massacre", "war",
    "nuclear", "missile", "invasion", "terrorism", "hostage",
}

_MEDIUM_SEVERITY_KEYWORDS = {
    "conflict", "crisis", "sanctions", "protest", "unrest", "coup",
    "emergency", "evacuation", "military", "threat", "arrested",
    "cybersecurity", "breach", "hacked", "embargo", "blackout",
}


def _severity_from_text(text: str) -> int:
    """Estimate signal severity from headline/description text."""
    lower = text.lower()
    for kw in _HIGH_SEVERITY_KEYWORDS:
        if kw in lower:
            return 4
    for kw in _MEDIUM_SEVERITY_KEYWORDS:
        if kw in lower:
            return 3
    return 2


class NewsAPIFeed(BaseFeed):
    """NewsAPI.org breaking news feed.

    Requires a NewsAPI key (settings.newsapi_key or env NEWSAPI_KEY).
    If no key is configured, logs a warning and returns empty results.
    """

    name = "newsapi"
    interval_seconds = 1800  # 30 minutes

    def __init__(self) -> None:
        super().__init__()
        self._api_key: str = settings.newsapi_key
        self._seen_urls: set[str] = set()

        if not self._api_key:
            logger.warning(
                "NewsAPI feed: no API key configured (set NEWSAPI_KEY in .env). "
                "Feed will return empty results."
            )

    async def fetch(self) -> list[dict[str, Any]]:
        if not self._api_key:
            return []

        articles = await self._fetch_headlines()

        # Fall back to /everything with crisis-related query if headlines are empty
        if not articles:
            articles = await self._fetch_everything()

        # Deduplicate by URL
        new_articles: list[dict[str, Any]] = []
        for art in articles:
            url = art.get("url", "")
            if url and url not in self._seen_urls:
                self._seen_urls.add(url)
                new_articles.append(art)

        # Cap seen URLs to prevent unbounded growth
        if len(self._seen_urls) > 5000:
            self._seen_urls = set(list(self._seen_urls)[-5000:])

        return new_articles

    async def _fetch_headlines(self) -> list[dict[str, Any]]:
        """Fetch top headlines from /v2/top-headlines."""
        params = {
            "apiKey": self._api_key,
            "country": "us",
            "category": "general",
            "pageSize": "50",
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(NEWSAPI_HEADLINES_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
                if data.get("status") != "ok":
                    logger.warning("NewsAPI headlines returned status: %s", data.get("status"))
                    return []
                return data.get("articles", [])
        except Exception:
            logger.exception("NewsAPI headlines fetch failed")
            return []

    async def _fetch_everything(self) -> list[dict[str, Any]]:
        """Fall back to /v2/everything with crisis-related query."""
        params = {
            "apiKey": self._api_key,
            "q": "conflict OR crisis OR sanctions",
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": "30",
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(NEWSAPI_EVERYTHING_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
                if data.get("status") != "ok":
                    logger.warning("NewsAPI everything returned status: %s", data.get("status"))
                    return []
                return data.get("articles", [])
        except Exception:
            logger.exception("NewsAPI everything fetch failed")
            return []

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for article in raw_data:
            title = article.get("title") or ""
            description = article.get("description") or ""
            url = article.get("url") or ""
            source_name = (article.get("source") or {}).get("name", "")
            author = article.get("author") or ""
            published = article.get("publishedAt")

            if not title:
                continue

            # Parse published date
            if isinstance(published, str):
                try:
                    ts = datetime.fromisoformat(published.replace("Z", "+00:00"))
                except ValueError:
                    ts = now
            else:
                ts = now

            # Compute severity from title + description
            combined_text = f"{title} {description}"
            severity = _severity_from_text(combined_text)

            summary = title
            if source_name:
                summary = f"[{source_name}] {title}"

            signals.append({
                "module": "crisis",
                "category": "news_headline",
                "severity": severity,
                "location": "",
                "timestamp": ts,
                "summary": summary,
                "raw_data": {
                    "title": title,
                    "description": description,
                    "url": url,
                    "source": source_name,
                    "author": author,
                    "published_at": published,
                },
                "entity_ids": [],
                "feed_source": "newsapi",
            })

        return signals
