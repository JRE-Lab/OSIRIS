"""AIS vessel tracking feed — real AISStream.io WebSocket or demo fallback."""
from __future__ import annotations

import asyncio
import json
import logging
import random
from datetime import datetime, timezone

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# Demo shipping lanes for fallback mode
SHIPPING_LANES = [
    {"name": "English Channel", "lat_range": (50.5, 51.2), "lon_range": (-1.5, 1.8)},
    {"name": "Strait of Malacca", "lat_range": (1.2, 2.5), "lon_range": (101.5, 104.2)},
    {"name": "Suez Canal Approach", "lat_range": (29.5, 31.5), "lon_range": (32.0, 34.0)},
    {"name": "Panama Canal", "lat_range": (8.5, 9.5), "lon_range": (-80.0, -79.0)},
    {"name": "South China Sea", "lat_range": (8.0, 16.0), "lon_range": (110.0, 118.0)},
    {"name": "Gulf of Aden", "lat_range": (11.5, 13.0), "lon_range": (43.0, 48.0)},
    {"name": "Mediterranean", "lat_range": (34.0, 37.0), "lon_range": (10.0, 25.0)},
    {"name": "North Sea", "lat_range": (53.0, 57.0), "lon_range": (1.0, 7.0)},
    {"name": "US East Coast", "lat_range": (28.0, 40.0), "lon_range": (-80.0, -70.0)},
    {"name": "Persian Gulf", "lat_range": (24.0, 27.0), "lon_range": (50.0, 56.0)},
    {"name": "Strait of Hormuz", "lat_range": (25.5, 27.0), "lon_range": (55.5, 57.5)},
    {"name": "Taiwan Strait", "lat_range": (23.0, 25.5), "lon_range": (118.0, 121.0)},
    {"name": "Bab el-Mandeb", "lat_range": (12.2, 13.0), "lon_range": (43.0, 44.0)},
    {"name": "Cape of Good Hope", "lat_range": (-35.0, -33.0), "lon_range": (17.0, 20.0)},
    {"name": "Baltic Sea", "lat_range": (54.0, 60.0), "lon_range": (12.0, 24.0)},
    {"name": "Bay of Bengal", "lat_range": (10.0, 18.0), "lon_range": (80.0, 90.0)},
    {"name": "Sea of Japan", "lat_range": (35.0, 42.0), "lon_range": (129.0, 138.0)},
    {"name": "Black Sea", "lat_range": (41.0, 44.0), "lon_range": (28.0, 40.0)},
    {"name": "Caribbean", "lat_range": (15.0, 22.0), "lon_range": (-78.0, -62.0)},
    {"name": "Mozambique Channel", "lat_range": (-20.0, -14.0), "lon_range": (36.0, 44.0)},
]

VESSEL_TYPES = ["Cargo", "Tanker", "Container", "Bulk Carrier", "Fishing", "Passenger", "Naval", "Tug"]
FLAGS = ["Panama", "Liberia", "Marshall Islands", "Hong Kong", "Singapore", "Malta", "Bahamas", "Greece", "China", "Japan", "Norway", "US"]


class AISFeed(BaseFeed):
    name = "ais"
    interval_seconds = 30
    enabled = True

    def __init__(self):
        super().__init__()
        self._ws_task: asyncio.Task | None = None
        self._buffer: list[dict] = []
        self._demo_vessels: list[dict] = []

    async def fetch(self) -> list[dict]:
        """Fetch AIS data from real WebSocket or generate demo data."""
        if settings.aisstream_api_key:
            return await self._fetch_real()
        self.is_sample = True
        return self._fetch_demo()

    async def _fetch_real(self) -> list[dict]:
        """Pull buffered messages from AISStream WebSocket."""
        # Start WebSocket listener if not running
        if self._ws_task is None or self._ws_task.done():
            self._ws_task = asyncio.create_task(self._ws_listener())

        # Drain buffer
        messages = self._buffer.copy()
        self._buffer.clear()
        return messages

    async def _ws_listener(self):
        """Background WebSocket connection to AISStream.io."""
        try:
            import websockets
        except ImportError:
            logger.warning("websockets package not installed, using demo AIS data")
            return

        url = "wss://stream.aisstream.io/v0/stream"
        subscribe_msg = json.dumps({
            "APIKey": settings.aisstream_api_key,
            "BoundingBoxes": [
                [[-90, -180], [90, 180]]  # Global coverage
            ],
            "FiltersShipMMSI": [],
            "FilterMessageTypes": ["PositionReport", "ShipStaticData"],
        })

        while True:
            try:
                async with websockets.connect(url) as ws:
                    await ws.send(subscribe_msg)
                    logger.info("AISStream WebSocket connected (global coverage)")

                    async for msg in ws:
                        try:
                            data = json.loads(msg)
                            parsed = self._parse_ais_message(data)
                            if parsed:
                                self._buffer.append(parsed)
                                # Cap buffer at 500 to prevent memory issues
                                if len(self._buffer) > 500:
                                    self._buffer = self._buffer[-300:]
                        except json.JSONDecodeError:
                            continue

            except Exception as e:
                logger.warning("AISStream WebSocket error: %s. Reconnecting in 10s...", e)
                await asyncio.sleep(10)

    def _parse_ais_message(self, data: dict) -> dict | None:
        """Parse an AISStream message into a raw dict."""
        msg_type = data.get("MessageType", "")
        metadata = data.get("MetaData", {})
        message = data.get("Message", {})

        mmsi = str(metadata.get("MMSI", ""))
        name = metadata.get("ShipName", "Unknown").strip()
        lat = metadata.get("latitude")
        lon = metadata.get("longitude")

        if lat is None or lon is None:
            return None

        if msg_type == "PositionReport":
            pos = message.get("PositionReport", {})
            return {
                "mmsi": mmsi,
                "name": name,
                "lat": float(lat),
                "lon": float(lon),
                "speed_kts": pos.get("Sog", 0),
                "course_deg": pos.get("Cog", 0),
                "heading_deg": pos.get("TrueHeading", 0),
                "nav_status": pos.get("NavigationalStatus", 0),
                "ship_type": metadata.get("ShipType", "Unknown"),
                "flag_country": metadata.get("country", ""),
                "source": "aisstream",
                "timestamp": metadata.get("time_utc", datetime.now(timezone.utc).isoformat()),
            }
        elif msg_type == "ShipStaticData":
            static = message.get("ShipStaticData", {})
            return {
                "mmsi": mmsi,
                "name": name,
                "lat": float(lat),
                "lon": float(lon),
                "imo": static.get("ImoNumber", ""),
                "call_sign": static.get("CallSign", ""),
                "ship_type": static.get("Type", "Unknown"),
                "destination": static.get("Destination", ""),
                "eta": static.get("Eta", {}),
                "dimension": static.get("Dimension", {}),
                "flag_country": metadata.get("country", ""),
                "source": "aisstream",
                "timestamp": metadata.get("time_utc", datetime.now(timezone.utc).isoformat()),
            }
        return None

    def _fetch_demo(self) -> list[dict]:
        """Generate demo vessel data across global shipping lanes."""
        if not self._demo_vessels:
            self._demo_vessels = self._generate_initial_fleet()

        # Move vessels slightly
        for v in self._demo_vessels:
            v["lat"] += random.uniform(-0.05, 0.05)
            v["lon"] += random.uniform(-0.05, 0.05)
            v["speed_kts"] = max(0, v["speed_kts"] + random.uniform(-1, 1))
            v["course_deg"] = (v["course_deg"] + random.uniform(-5, 5)) % 360

        return self._demo_vessels.copy()

    def _generate_initial_fleet(self) -> list[dict]:
        """Create initial demo vessel fleet."""
        vessels = []
        for i in range(50):
            lane = random.choice(SHIPPING_LANES)
            vessels.append({
                "mmsi": f"{random.randint(200000000, 799999999)}",
                "name": f"MV {lane['name'].split()[0].upper()} {random.choice(['STAR', 'SPIRIT', 'QUEEN', 'EXPRESS', 'GLORY', 'PRIDE', 'DAWN', 'FORTUNE', 'HOPE', 'NOBLE'])} {random.randint(1, 99)}",
                "lat": random.uniform(*lane["lat_range"]),
                "lon": random.uniform(*lane["lon_range"]),
                "speed_kts": random.uniform(5, 22),
                "course_deg": random.uniform(0, 360),
                "heading_deg": random.uniform(0, 360),
                "ship_type": random.choice(VESSEL_TYPES),
                "flag_country": random.choice(FLAGS),
                "destination": random.choice(["ROTTERDAM", "SINGAPORE", "SHANGHAI", "DUBAI", "HOUSTON", "YOKOHAMA", "SANTOS", "BUSAN"]),
                "source": "demo",
            })
        return vessels

    async def normalize(self, raw: list[dict]) -> list[dict]:
        """Normalize AIS data to signals."""
        now = datetime.now(timezone.utc)
        signals = []
        seen_mmsi = set()

        for v in raw:
            mmsi = v.get("mmsi", "")
            if not mmsi or mmsi in seen_mmsi:
                continue
            seen_mmsi.add(mmsi)

            speed = v.get("speed_kts", 0)
            severity = 1
            if speed > 20:
                severity = 2
            if speed == 0 and v.get("nav_status") not in (1, 5):  # Not anchored/moored
                severity = 3  # Possible loitering

            signals.append({
                "module": "maritime",
                "category": "vessel_position",
                "severity": severity,
                "location": f"{v.get('flag_country', 'Unknown')} — {v.get('destination', '')}",
                "lat": v.get("lat"),
                "lon": v.get("lon"),
                "timestamp": now,
                "summary": f"Vessel {v.get('name', 'Unknown')} (MMSI: {mmsi}) — {v.get('ship_type', 'Unknown')}, {speed:.1f}kn, heading {v.get('course_deg', 0):.0f}°",
                "raw_data": v,
                "entity_ids": [],
                "feed_source": "ais",
            })

        return signals[:200]  # Cap at 200 per cycle
