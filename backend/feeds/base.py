from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from backend.core.schemas import FeedStatus

logger = logging.getLogger(__name__)


class BaseFeed(ABC):
    """Base class for all real-time data feeds."""

    name: str = "unknown"
    interval_seconds: int = 300  # 5 min default
    enabled: bool = True

    def __init__(self):
        self.status: str = "idle"  # idle|connected|sample|error|disabled
        self.last_fetch: datetime | None = None
        self.signal_count: int = 0
        self.error_message: str = ""
        self.is_sample: bool = False  # set by feeds that fall back to made-up data

    @abstractmethod
    async def fetch(self) -> list[dict[str, Any]]:
        """Fetch raw data from source. Returns list of raw data dicts."""
        ...

    @abstractmethod
    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Normalize raw data into signal-ready dicts."""
        ...

    async def run_cycle(self) -> list[dict[str, Any]]:
        """Execute one fetch-normalize cycle."""
        if not self.enabled:
            self.status = "disabled"
            return []

        try:
            raw = await self.fetch()
            signals = await self.normalize(raw)
            if self.is_sample:
                for sig in signals:
                    sig["summary"] = f"[SAMPLE] {sig.get('summary', '')}"
                    sig["raw_data"] = {**sig.get("raw_data", {}), "sample": True}
            self.status = "sample" if self.is_sample else "connected"
            self.last_fetch = datetime.now(timezone.utc)
            self.signal_count += len(signals)
            self.error_message = ""
            return signals
        except Exception as e:
            self.status = "error"
            self.error_message = str(e)
            logger.exception("Feed %s error: %s", self.name, e)
            return []

    def get_status(self) -> FeedStatus:
        return FeedStatus(
            name=self.name,
            enabled=self.enabled,
            status=self.status if self.enabled else "disabled",
            last_fetch=self.last_fetch,
            signal_count=self.signal_count,
            error_message=self.error_message,
        )
