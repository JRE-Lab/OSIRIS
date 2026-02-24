"""Twitter/X Feed — stub that activates when TWITTER_BEARER_TOKEN is set."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

TWITTER_SEARCH_URL = "https://api.twitter.com/2/tweets/search/recent"

_SEARCH_KEYWORDS = [
    "OSINT",
    "breaking news",
    "conflict",
    "sanctions",
]


class TwitterFeed(BaseFeed):
    """Twitter/X recent-search feed.

    Requires TWITTER_BEARER_TOKEN to be set in environment/.env.
    Without a token, logs a one-time warning and returns empty results.
    """

    name = "twitter"
    interval_seconds = 300  # 5 minutes

    def __init__(self) -> None:
        super().__init__()
        self._warned_no_token: bool = False

    async def fetch(self) -> list[dict[str, Any]]:
        token = settings.twitter_bearer_token
        if not token:
            if not self._warned_no_token:
                logger.warning(
                    "Twitter feed: TWITTER_BEARER_TOKEN not set. "
                    "Feed will return empty results until configured."
                )
                self._warned_no_token = True
            return []

        query = " OR ".join(f'"{kw}"' for kw in _SEARCH_KEYWORDS)
        all_tweets: list[dict[str, Any]] = []

        try:
            async with httpx.AsyncClient(
                timeout=20,
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": "OSIRIS/1.0 intelligence-monitor",
                },
            ) as client:
                resp = await client.get(
                    TWITTER_SEARCH_URL,
                    params={
                        "query": query,
                        "max_results": 50,
                        "tweet.fields": "created_at,public_metrics,author_id,lang",
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                tweets = data.get("data", [])
                for tweet in tweets:
                    all_tweets.append(tweet)

        except httpx.HTTPStatusError as e:
            logger.warning("Twitter API error %s: %s", e.response.status_code, e)
        except Exception as e:
            logger.warning("Twitter feed error: %s", e)

        return all_tweets

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for tweet in raw_data:
            tweet_id = tweet.get("id", "")
            text = tweet.get("text", "")
            created_at = tweet.get("created_at", "")
            author_id = tweet.get("author_id", "")
            metrics = tweet.get("public_metrics", {})
            retweets = metrics.get("retweet_count", 0) or 0
            likes = metrics.get("like_count", 0) or 0
            replies = metrics.get("reply_count", 0) or 0

            # Severity based on engagement
            total_engagement = retweets + likes + replies
            if total_engagement > 10000:
                severity = 3
            elif total_engagement > 1000:
                severity = 2
            else:
                severity = 1

            # Parse timestamp
            try:
                ts = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                ts = now

            summary = (
                f"[Twitter] {text[:200]} "
                f"({retweets:,} RT, {likes:,} likes)"
            )

            signals.append({
                "module": "social",
                "category": "twitter",
                "severity": severity,
                "location": "",
                "lat": None,
                "lon": None,
                "timestamp": ts,
                "summary": summary,
                "raw_data": {
                    "tweet_id": tweet_id,
                    "text": text,
                    "author_id": author_id,
                    "retweets": retweets,
                    "likes": likes,
                    "replies": replies,
                    "url": f"https://x.com/i/status/{tweet_id}" if tweet_id else "",
                    "created_at": created_at,
                },
                "entity_ids": [],
                "feed_source": "twitter",
            })

        return signals
