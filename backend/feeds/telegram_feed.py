"""Telegram public channel monitoring feed for OSINT collection."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# Default channels to monitor (public OSINT/conflict channels)
DEFAULT_CHANNELS = [
    "bbcnews",
    "raboronok",
    "insiderukr",
    "ryaboronok",
    "mod_russia_en",
    "aaboronok",
]


class TelegramFeed(BaseFeed):
    name = "telegram"
    interval_seconds = 300  # 5 minutes
    enabled = True

    def __init__(self):
        super().__init__()
        self._client = None
        self._channels = DEFAULT_CHANNELS

    async def _get_client(self):
        """Initialize Telethon client if credentials are available."""
        if self._client is not None:
            return self._client

        if not settings.telegram_api_id or not settings.telegram_api_hash:
            return None

        try:
            from telethon import TelegramClient
            self._client = TelegramClient(
                "data/telegram_session",
                int(settings.telegram_api_id),
                settings.telegram_api_hash,
            )
            await self._client.start()
            logger.info("Telegram client connected")
            return self._client
        except ImportError:
            logger.warning("telethon not installed, Telegram feed disabled")
            return None
        except Exception as e:
            logger.warning("Telegram client failed: %s", e)
            return None

    async def fetch(self) -> list[dict]:
        """Fetch recent messages from monitored channels."""
        client = await self._get_client()
        if not client:
            self.is_sample = True
            return self._fetch_demo()

        messages = []
        for channel_name in self._channels:
            try:
                channel = await client.get_entity(channel_name)
                async for msg in client.iter_messages(channel, limit=10):
                    if not msg.text:
                        continue
                    messages.append({
                        "channel": channel_name,
                        "message_id": msg.id,
                        "text": msg.text[:500],
                        "date": msg.date.isoformat() if msg.date else None,
                        "views": getattr(msg, "views", 0) or 0,
                        "forwards": getattr(msg, "forwards", 0) or 0,
                        "has_media": msg.media is not None,
                        "sender": str(getattr(msg.sender, "username", "")) if msg.sender else "",
                    })
            except Exception as e:
                logger.debug("Telegram channel %s error: %s", channel_name, e)

        return messages

    def _fetch_demo(self) -> list[dict]:
        """Generate demo Telegram-style messages when no API credentials."""
        import random
        demo_messages = [
            {"channel": "conflict_monitor", "text": "Reports of increased military movement near border region. Multiple convoys observed heading east.", "views": random.randint(5000, 50000)},
            {"channel": "osint_aggregator", "text": "Satellite imagery from commercial provider shows new construction at military facility. Analysis pending.", "views": random.randint(2000, 30000)},
            {"channel": "crisis_alert", "text": "Local sources report disruption to critical infrastructure. Power outages affecting 3 provinces.", "views": random.randint(10000, 80000)},
            {"channel": "maritime_watch", "text": "AIS signal lost for bulk carrier in contested waters. Last known position 12.4N 43.2E.", "views": random.randint(3000, 25000)},
            {"channel": "cyber_intel", "text": "New ransomware variant targeting energy sector identified. IOCs published in follow-up post.", "views": random.randint(8000, 40000)},
        ]
        now = datetime.now(timezone.utc)
        return [
            {**m, "message_id": random.randint(10000, 99999), "date": now.isoformat(), "forwards": random.randint(100, 5000), "has_media": random.random() > 0.5, "sender": ""}
            for m in random.sample(demo_messages, min(3, len(demo_messages)))
        ]

    async def normalize(self, raw: list[dict]) -> list[dict]:
        """Normalize Telegram messages to signals."""
        now = datetime.now(timezone.utc)
        signals = []

        for msg in raw:
            text = msg.get("text", "")
            views = msg.get("views", 0)
            channel = msg.get("channel", "unknown")

            # Basic severity from engagement
            severity = 1
            if views > 50000:
                severity = 4
            elif views > 20000:
                severity = 3
            elif views > 5000:
                severity = 2

            # Keyword-based severity boost
            high_keywords = ["attack", "explosion", "killed", "missile", "nuclear", "emergency", "evacuat"]
            if any(kw in text.lower() for kw in high_keywords):
                severity = min(5, severity + 1)

            signals.append({
                "module": "social",
                "category": "telegram",
                "severity": severity,
                "location": "",
                "timestamp": now,
                "summary": f"[Telegram/@{channel}] {text[:200]}",
                "raw_data": msg,
                "entity_ids": [],
                "feed_source": "telegram",
            })

        return signals
