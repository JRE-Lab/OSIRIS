from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from backend.core.ai_engine import ai_engine
from backend.core.config import settings
from backend.core.database import Signal, Entity, async_session
from backend.core.event_bus import event_bus
from backend.core.schemas import FeedStatus
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)


class FeedManager:
    """Manages all data feed lifecycles and scheduling."""

    def __init__(self):
        self._feeds: dict[str, BaseFeed] = {}
        self._scheduler = AsyncIOScheduler()

    def register(self, feed: BaseFeed):
        self._feeds[feed.name] = feed
        logger.info("Registered feed: %s (interval: %ds)", feed.name, feed.interval_seconds)

    async def start(self):
        """Start all enabled feeds on their schedules."""
        for name, feed in self._feeds.items():
            if feed.enabled:
                self._scheduler.add_job(
                    self._run_feed,
                    "interval",
                    seconds=feed.interval_seconds,
                    args=[name],
                    id=f"feed_{name}",
                    replace_existing=True,
                    max_instances=1,
                )
        self._scheduler.start()
        logger.info("Feed manager started with %d feeds", len(self._feeds))

    async def stop(self):
        self._scheduler.shutdown(wait=False)
        logger.info("Feed manager stopped")

    async def _run_feed(self, feed_name: str):
        feed = self._feeds.get(feed_name)
        if not feed or not feed.enabled:
            return

        signals = await feed.run_cycle()
        if not signals:
            return

        # Store signals in DB and publish events
        async with async_session() as db:
            for sig_data in signals:
                signal = Signal(
                    module=sig_data.get("module", feed_name),
                    category=sig_data.get("category", ""),
                    severity=sig_data.get("severity", 1),
                    location=sig_data.get("location", ""),
                    lat=sig_data.get("lat"),
                    lon=sig_data.get("lon"),
                    timestamp=sig_data.get("timestamp", datetime.now(timezone.utc)),
                    summary=sig_data.get("summary", ""),
                    raw_data=json.dumps(sig_data.get("raw_data", {})),
                    entity_ids=json.dumps(sig_data.get("entity_ids", [])),
                    feed_source=feed_name,
                )
                db.add(signal)
            await db.commit()

        # AI entity extraction for high-severity signals (severity >= 3)
        if settings.anthropic_api_key and ai_engine.get_budget_remaining() > 0:
            high_sev = [s for s in signals if s.get("severity", 1) >= 3]
            for sig_data in high_sev[:3]:  # Max 3 per cycle to control costs
                try:
                    entities = await ai_engine.extract_entities(
                        sig_data.get("summary", ""),
                        context=f"Module: {sig_data.get('module', feed_name)}"
                    )
                    if entities:
                        async with async_session() as db2:
                            for ent in entities:
                                existing = await db2.execute(
                                    select(Entity).where(Entity.name == ent.get("name", ""))
                                )
                                if not existing.scalar_one_or_none():
                                    db2.add(Entity(
                                        name=ent.get("name", "Unknown"),
                                        entity_type=ent.get("type", "unknown"),
                                        module_source=sig_data.get("module", feed_name),
                                        aliases="[]",
                                        metadata_=json.dumps({"confidence": ent.get("confidence", 0.5), "source_signal": sig_data.get("summary", "")}),
                                    ))
                            await db2.commit()
                except Exception as e:
                    logger.debug("AI extraction skipped: %s", e)

        # Publish to event bus for real-time push
        await event_bus.publish("signals.batch", {
            "feed": feed_name,
            "count": len(signals),
            "signals": signals[:5],  # Only first 5 for the event
        })

    def toggle_feed(self, feed_name: str, enabled: bool) -> bool:
        feed = self._feeds.get(feed_name)
        if not feed:
            return False
        feed.enabled = enabled
        if enabled:
            if not self._scheduler.get_job(f"feed_{feed_name}"):
                self._scheduler.add_job(
                    self._run_feed,
                    "interval",
                    seconds=feed.interval_seconds,
                    args=[feed_name],
                    id=f"feed_{feed_name}",
                    replace_existing=True,
                    max_instances=1,
                )
        else:
            job = self._scheduler.get_job(f"feed_{feed_name}")
            if job:
                job.remove()
            feed.status = "disabled"
        return True

    def get_all_status(self) -> dict[str, FeedStatus]:
        return {name: feed.get_status() for name, feed in self._feeds.items()}

    def get_feed(self, name: str) -> BaseFeed | None:
        return self._feeds.get(name)


# Singleton
feed_manager = FeedManager()
