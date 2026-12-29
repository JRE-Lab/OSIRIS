from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"

# WMD/CBRNE dual-use and proliferation keywords for cross-module tagging
_WMD_KEYWORDS = [
    "nuclear", "centrifuge", "uranium", "plutonium", "enrichment",
    "chemical weapon", "nerve agent", "biological weapon", "bioweapon",
    "missile test", "ballistic missile", "icbm", "warhead",
    "proliferation", "iaea", "wmd", "cbrne", "nonproliferation",
    "yellowcake", "heavy water", "radiological", "dirty bomb",
]


class GDELTFeed(BaseFeed):
    """GDELT 2.0 Document API feed for global event monitoring."""

    name = "gdelt"
    interval_seconds = 900  # 15 minutes

    def __init__(self):
        super().__init__()
        self._seen_urls: set[str] = set()

    async def fetch(self) -> list[dict[str, Any]]:
        params = {
            "query": "(conflict OR crisis OR protest OR attack OR sanctions)",
            "mode": "artlist",
            "maxrecords": "50",
            "format": "json",
            "sort": "datedesc",
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(GDELT_DOC_API, params=params)
                resp.raise_for_status()
                data = resp.json()
                articles = data.get("articles", [])

                new_articles = []
                for art in articles:
                    url = art.get("url", "")
                    if url and url not in self._seen_urls:
                        self._seen_urls.add(url)
                        new_articles.append(art)

                # Cap seen URLs
                if len(self._seen_urls) > 5000:
                    self._seen_urls = set(list(self._seen_urls)[-5000:])

                return new_articles
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError(f"GDELT request failed: {exc!r}") from exc

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals = []
        for art in raw_data:
            title = art.get("title", "")
            tone = art.get("tone", 0)

            # Map GDELT tone to severity (negative tone = higher severity)
            if isinstance(tone, (int, float)):
                if tone < -5:
                    severity = 4
                elif tone < -2:
                    severity = 3
                elif tone < 0:
                    severity = 2
                else:
                    severity = 1
            else:
                severity = 1

            # Detect WMD/CBRNE content for cross-module tagging
            title_lower = title.lower()
            is_wmd = any(kw in title_lower for kw in _WMD_KEYWORDS)

            signals.append({
                "module": "crisis",
                "category": "gdelt_event",
                "severity": severity,
                "location": art.get("sourcecountry", ""),
                "timestamp": datetime.now(timezone.utc),
                "summary": title,
                "raw_data": {
                    "url": art.get("url", ""),
                    "domain": art.get("domain", ""),
                    "language": art.get("language", ""),
                    "tone": tone,
                    "source_country": art.get("sourcecountry", ""),
                },
                "entity_ids": [],
            })

            # Duplicate signal to WMD module if proliferation-related
            if is_wmd:
                signals.append({
                    "module": "wmd",
                    "category": "proliferation_intel",
                    "severity": max(severity, 3),  # WMD content is at least severity 3
                    "location": art.get("sourcecountry", ""),
                    "timestamp": datetime.now(timezone.utc),
                    "summary": title,
                    "raw_data": {
                        "url": art.get("url", ""),
                        "domain": art.get("domain", ""),
                        "language": art.get("language", ""),
                        "tone": tone,
                        "source_country": art.get("sourcecountry", ""),
                        "wmd_keywords": [kw for kw in _WMD_KEYWORDS if kw in title_lower],
                    },
                    "entity_ids": [],
                })
        return signals
