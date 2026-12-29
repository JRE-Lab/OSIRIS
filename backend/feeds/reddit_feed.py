"""Reddit Feed — pulls from public JSON endpoints (no API key required)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# Subreddits to monitor for OSINT-relevant content
_SUBREDDITS = [
    "worldnews",
    "geopolitics",
    "intelligence",
    "OSINT",
    "cybersecurity",
]

_USER_AGENT = "OSIRIS/1.0 intelligence-monitor"


class RedditFeed(BaseFeed):
    """Reddit public JSON feed for OSINT-relevant subreddits.

    Uses the public .json endpoint (no API key needed).
    Backs off gracefully on 429 rate-limit responses.
    Deduplicates posts by URL.
    """

    name = "reddit"
    interval_seconds = 600  # 10 minutes

    def __init__(self) -> None:
        super().__init__()
        self._seen_urls: set[str] = set()
        self._backoff_until: float = 0.0  # timestamp when backoff expires
        self._rate_limited_warned: bool = False

    async def fetch(self) -> list[dict[str, Any]]:
        now_ts = datetime.now(timezone.utc).timestamp()

        # Respect backoff
        if now_ts < self._backoff_until:
            remaining = int(self._backoff_until - now_ts)
            logger.debug("Reddit feed: backing off for %ds", remaining)
            return []

        all_posts: list[dict[str, Any]] = []
        failed = 0

        async with httpx.AsyncClient(
            timeout=20,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        ) as client:
            for sub in _SUBREDDITS:
                try:
                    url = f"https://www.reddit.com/r/{sub}/hot.json?limit=25"
                    resp = await client.get(url)

                    if resp.status_code == 429:
                        # Rate limited — back off for 120 seconds
                        self._backoff_until = now_ts + 120
                        if not self._rate_limited_warned:
                            logger.warning(
                                "Reddit feed: rate limited (429). Backing off 120s."
                            )
                            self._rate_limited_warned = True
                        break

                    resp.raise_for_status()
                    data = resp.json()
                    self._rate_limited_warned = False

                    children = data.get("data", {}).get("children", [])
                    for child in children:
                        post = child.get("data", {})
                        if post:
                            post["_subreddit"] = sub
                            all_posts.append(post)

                except httpx.HTTPStatusError as e:
                    failed += 1
                    logger.debug("Reddit r/%s returned %s", sub, e.response.status_code)
                except Exception as e:
                    failed += 1
                    logger.debug("Reddit r/%s fetch error: %s", sub, e)

        if failed == len(_SUBREDDITS):
            raise RuntimeError("Reddit refused every request. It now blocks most use without an API key.")
        return all_posts

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for post in raw_data:
            permalink = post.get("permalink", "")
            post_url = f"https://www.reddit.com{permalink}" if permalink else post.get("url", "")

            # Deduplicate by URL
            if post_url in self._seen_urls:
                continue
            self._seen_urls.add(post_url)

            # Cap seen URLs to avoid memory growth
            if len(self._seen_urls) > 5000:
                # Keep the most recent half
                self._seen_urls = set(list(self._seen_urls)[-2500:])

            title = post.get("title", "")
            subreddit = post.get("_subreddit", post.get("subreddit", ""))
            ups = post.get("ups", 0) or 0
            num_comments = post.get("num_comments", 0) or 0
            author = post.get("author", "")
            selftext = (post.get("selftext", "") or "")[:500]
            created_utc = post.get("created_utc", 0)

            # Severity based on upvotes
            if ups > 5000:
                severity = 3
            elif ups > 1000:
                severity = 2
            else:
                severity = 1

            summary = (
                f"[r/{subreddit}] {title} "
                f"({ups:,} upvotes, {num_comments:,} comments)"
            )

            signals.append({
                "module": "social",
                "category": "reddit",
                "severity": severity,
                "location": "",
                "lat": None,
                "lon": None,
                "timestamp": (
                    datetime.fromtimestamp(created_utc, tz=timezone.utc)
                    if created_utc
                    else now
                ),
                "summary": summary,
                "raw_data": {
                    "subreddit": subreddit,
                    "title": title,
                    "author": author,
                    "url": post_url,
                    "upvotes": ups,
                    "num_comments": num_comments,
                    "selftext_preview": selftext,
                    "created_utc": created_utc,
                },
                "entity_ids": [],
                "feed_source": "reddit",
            })

        return signals
