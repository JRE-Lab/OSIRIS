from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import feedparser
import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# WMD/CBRNE keywords for cross-module tagging
_WMD_KEYWORDS = [
    "nuclear", "centrifuge", "uranium", "plutonium", "enrichment",
    "chemical weapon", "nerve agent", "biological weapon", "bioweapon",
    "missile test", "ballistic missile", "icbm", "warhead",
    "proliferation", "iaea", "wmd", "cbrne", "nonproliferation",
    "yellowcake", "heavy water", "radiological", "dirty bomb",
]


class RSSFeed(BaseFeed):
    """Aggregates multiple RSS feeds for crisis monitoring and disinformation tracking."""

    name = "rss"
    interval_seconds = 300  # 5 minutes

    def __init__(self):
        super().__init__()
        self._seen_ids: set[str] = set()
        self._max_seen = 10000

    async def fetch(self) -> list[dict[str, Any]]:
        feeds = settings.rss_feed_list
        if not feeds:
            return []

        all_entries = []
        failed = 0
        async with httpx.AsyncClient(timeout=30) as client:
            for feed_url in feeds:
                try:
                    resp = await client.get(feed_url)
                    resp.raise_for_status()
                    parsed = feedparser.parse(resp.text)
                    for entry in parsed.entries:
                        entry_id = entry.get("id") or entry.get("link", "")
                        if entry_id and entry_id not in self._seen_ids:
                            self._seen_ids.add(entry_id)
                            all_entries.append({
                                "id": entry_id,
                                "title": entry.get("title", ""),
                                "summary": entry.get("summary", ""),
                                "link": entry.get("link", ""),
                                "published": entry.get("published", ""),
                                "source": feed_url,
                            })
                except Exception:
                    failed += 1
                    logger.warning("Failed to fetch RSS feed: %s", feed_url)
        if failed == len(feeds):
            raise RuntimeError("No news feed could be reached")

        # Cap seen IDs
        if len(self._seen_ids) > self._max_seen:
            self._seen_ids = set(list(self._seen_ids)[-self._max_seen:])

        return all_entries

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals = []
        for entry in raw_data:
            # Basic severity heuristic from keywords
            text = (entry.get("title", "") + " " + entry.get("summary", "")).lower()
            severity = 1
            if any(w in text for w in ["war", "attack", "killed", "explosion", "crisis", "emergency"]):
                severity = 4
            elif any(w in text for w in ["protest", "sanctions", "threat", "conflict", "tensions"]):
                severity = 3
            elif any(w in text for w in ["warning", "concern", "risk", "instability"]):
                severity = 2

            # Detect WMD/CBRNE content for cross-module tagging
            is_wmd = any(kw in text for kw in _WMD_KEYWORDS)

            signals.append({
                "module": "crisis",
                "category": "news",
                "severity": severity,
                "location": "",
                "timestamp": datetime.now(timezone.utc),
                "summary": entry.get("title", ""),
                "raw_data": entry,
                "entity_ids": [],
            })

            # Duplicate signal to WMD module if proliferation-related
            if is_wmd:
                signals.append({
                    "module": "wmd",
                    "category": "proliferation_intel",
                    "severity": max(severity, 3),
                    "location": "",
                    "timestamp": datetime.now(timezone.utc),
                    "summary": entry.get("title", ""),
                    "raw_data": {**entry, "wmd_keywords": [kw for kw in _WMD_KEYWORDS if kw in text]},
                    "entity_ids": [],
                })
        return signals
