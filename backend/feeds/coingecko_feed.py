from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

COINGECKO_PRICE_URL = "https://api.coingecko.com/api/v3/simple/price"

# Coins to track: id -> display name
TRACKED_COINS: dict[str, str] = {
    "bitcoin": "Bitcoin (BTC)",
    "ethereum": "Ethereum (ETH)",
    "monero": "Monero (XMR)",
    "zcash": "Zcash (ZEC)",
}

# Alert thresholds for 24h price change (absolute percent)
ALERT_THRESHOLD_MEDIUM: float = 5.0   # severity 3
ALERT_THRESHOLD_HIGH: float = 10.0    # severity 4


class CoinGeckoFeed(BaseFeed):
    """CoinGecko crypto market data feed (free, no API key required).

    Tracks BTC, ETH, XMR, and ZEC prices with 24h change.
    Generates alerts when 24h change exceeds thresholds.
    """

    name = "coingecko"
    interval_seconds = 120  # 2 minutes

    def __init__(self) -> None:
        super().__init__()
        self._last_prices: dict[str, float] = {}

    async def fetch(self) -> list[dict[str, Any]]:
        params = {
            "ids": ",".join(TRACKED_COINS.keys()),
            "vs_currencies": "usd",
            "include_24hr_change": "true",
            "include_24hr_vol": "true",
            "include_market_cap": "true",
            "include_last_updated_at": "true",
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(COINGECKO_PRICE_URL, params=params)
                resp.raise_for_status()
                data = resp.json()

            results: list[dict[str, Any]] = []
            for coin_id, display_name in TRACKED_COINS.items():
                coin_data = data.get(coin_id)
                if coin_data is None:
                    continue

                results.append({
                    "coin_id": coin_id,
                    "display_name": display_name,
                    "price_usd": coin_data.get("usd", 0),
                    "change_24h_pct": coin_data.get("usd_24h_change", 0),
                    "volume_24h_usd": coin_data.get("usd_24h_vol", 0),
                    "market_cap_usd": coin_data.get("usd_market_cap", 0),
                    "last_updated": coin_data.get("last_updated_at", 0),
                })

            return results

        except Exception:
            logger.exception("CoinGecko fetch failed")
            return []

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for coin in raw_data:
            coin_id = coin.get("coin_id", "")
            display_name = coin.get("display_name", coin_id)
            price = coin.get("price_usd", 0)
            change_24h = coin.get("change_24h_pct", 0) or 0
            volume = coin.get("volume_24h_usd", 0)
            market_cap = coin.get("market_cap_usd", 0)

            # Determine severity based on 24h change
            abs_change = abs(change_24h)
            if abs_change >= ALERT_THRESHOLD_HIGH:
                severity = 4
            elif abs_change >= ALERT_THRESHOLD_MEDIUM:
                severity = 3
            else:
                severity = 1

            direction = "up" if change_24h >= 0 else "down"
            summary = (
                f"{display_name}: ${price:,.2f} ({direction} {abs_change:.1f}% 24h)"
            )

            if severity >= 3:
                summary = f"ALERT: {summary} - significant price movement"

            signals.append({
                "module": "crypto",
                "category": "market_data",
                "severity": severity,
                "location": "",
                "timestamp": now,
                "summary": summary,
                "raw_data": {
                    "coin_id": coin_id,
                    "display_name": display_name,
                    "price_usd": price,
                    "change_24h_pct": round(change_24h, 2),
                    "direction": direction,
                    "volume_24h_usd": volume,
                    "market_cap_usd": market_cap,
                },
                "entity_ids": [],
                "feed_source": "coingecko",
            })

            # Track prices for cross-cycle analysis
            self._last_prices[coin_id] = price

        return signals
