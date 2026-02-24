"""FAA / Flight Tracking Feed — uses OpenSky + FAA NOTAM data."""
from __future__ import annotations

import logging
import math
import random
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

OPENSKY_US_URL = (
    "https://opensky-network.org/api/states/all"
    "?lamin=24&lomin=-125&lamax=50&lomax=-66"
)

FAA_TFR_URL = "https://tfr.faa.gov/tfr2/list.html"

# ──────────────────────────────────────────────
# Major US airports for demo mode
# ──────────────────────────────────────────────

_US_AIRPORTS: list[dict[str, Any]] = [
    {"code": "JFK", "lat": 40.6413, "lon": -73.7781},
    {"code": "LAX", "lat": 33.9425, "lon": -118.4081},
    {"code": "ORD", "lat": 41.9742, "lon": -87.9073},
    {"code": "ATL", "lat": 33.6407, "lon": -84.4277},
    {"code": "DFW", "lat": 32.8998, "lon": -97.0403},
    {"code": "SFO", "lat": 37.6213, "lon": -122.3790},
    {"code": "MIA", "lat": 25.7959, "lon": -80.2870},
    {"code": "SEA", "lat": 47.4502, "lon": -122.3088},
    {"code": "DEN", "lat": 39.8561, "lon": -104.6737},
    {"code": "BOS", "lat": 42.3656, "lon": -71.0096},
]

_AIRLINE_PREFIXES = [
    ("UAL", "United Airlines"),
    ("DAL", "Delta Air Lines"),
    ("AAL", "American Airlines"),
    ("SWA", "Southwest Airlines"),
    ("JBU", "JetBlue Airways"),
]


def _generate_demo_flights(count: int = 40) -> list[dict[str, Any]]:
    """Generate realistic US domestic flights across major airports."""
    flights: list[dict[str, Any]] = []

    for i in range(count):
        prefix, airline = _AIRLINE_PREFIXES[i % len(_AIRLINE_PREFIXES)]
        flight_num = random.randint(100, 999)
        callsign = f"{prefix}{flight_num}"

        origin = _US_AIRPORTS[i % len(_US_AIRPORTS)]
        dest = _US_AIRPORTS[(i + random.randint(1, 5)) % len(_US_AIRPORTS)]

        # Interpolate position between origin and dest with some randomness
        progress = random.uniform(0.1, 0.9)
        lat = origin["lat"] + (dest["lat"] - origin["lat"]) * progress + random.uniform(-0.5, 0.5)
        lon = origin["lon"] + (dest["lon"] - origin["lon"]) * progress + random.uniform(-0.5, 0.5)

        # Phase-based altitude and speed
        if progress < 0.15:
            # Takeoff / climb
            alt_ft = random.randint(5000, 18000)
            speed_kts = random.randint(200, 320)
        elif progress > 0.85:
            # Descent / approach
            alt_ft = random.randint(3000, 15000)
            speed_kts = random.randint(180, 280)
        else:
            # En-route cruise FL350-FL410
            alt_ft = random.choice([35000, 36000, 37000, 38000, 39000, 40000, 41000])
            speed_kts = random.randint(440, 510)

        # Compute heading from origin to dest
        dlat = dest["lat"] - origin["lat"]
        dlon = dest["lon"] - origin["lon"]
        heading = math.degrees(math.atan2(dlon, dlat)) % 360

        flights.append({
            "icao24": f"{random.randint(0xA00001, 0xAFFFFF):06x}",
            "callsign": callsign,
            "origin_country": "United States",
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "altitude_ft": alt_ft,
            "altitude_m": round(alt_ft * 0.3048, 1),
            "velocity_kts": speed_kts,
            "velocity_ms": round(speed_kts * 0.514444, 1),
            "heading": round(heading + random.uniform(-3, 3), 1) % 360,
            "on_ground": False,
            "airline": airline,
            "origin_airport": origin["code"],
            "dest_airport": dest["code"],
            "timestamp": int(datetime.now(timezone.utc).timestamp()),
            "demo_mode": True,
        })

    return flights


# ──────────────────────────────────────────────
# FAA Flight Feed
# ──────────────────────────────────────────────

class FAAFlightFeed(BaseFeed):
    """FAA-focused US domestic flight tracking feed.

    Primary: OpenSky Network API filtered to continental US bounding box.
    Secondary: FAA TFR (Temporary Flight Restrictions) page scraping.
    Fallback: Generates 40 realistic demo flights across major US airports.
    """

    name = "faa_flights"
    interval_seconds = 45

    def __init__(self) -> None:
        super().__init__()
        self._username: str = settings.opensky_username
        self._password: str = settings.opensky_password
        self._demo_mode: bool = False
        self._tfr_warned: bool = False

    async def fetch(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        # 1. Try OpenSky for US-only flights
        try:
            results = await self._fetch_opensky_us()
            self._demo_mode = False
        except Exception:
            logger.warning("FAA feed: OpenSky US bbox unavailable, using demo data")
            self._demo_mode = True
            results = _generate_demo_flights(40)

        # 2. Try FAA TFR feed (best-effort, non-blocking)
        try:
            tfrs = await self._fetch_faa_tfrs()
            results.extend(tfrs)
        except Exception:
            if not self._tfr_warned:
                logger.debug("FAA TFR feed unavailable (non-critical)")
                self._tfr_warned = True

        return results

    async def _fetch_opensky_us(self) -> list[dict[str, Any]]:
        """Fetch OpenSky states filtered to continental US bounding box."""
        auth = None
        if self._username and self._password:
            auth = (self._username, self._password)

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(OPENSKY_US_URL, auth=auth)
            resp.raise_for_status()
            data = resp.json()

        raw_states = data.get("states") or []
        results: list[dict[str, Any]] = []

        for sv in raw_states:
            if not isinstance(sv, list) or len(sv) < 17:
                continue
            if sv[5] is None or sv[6] is None:
                continue
            # Only US-origin or any aircraft in US airspace
            lat = sv[6]
            lon = sv[5]
            alt_m = sv[7] if sv[7] is not None else (sv[13] or 0)
            vel_ms = sv[9] or 0

            results.append({
                "icao24": sv[0] or "",
                "callsign": (sv[1] or "").strip(),
                "origin_country": sv[2] or "",
                "lat": lat,
                "lon": lon,
                "altitude_m": alt_m,
                "altitude_ft": round(alt_m / 0.3048, 0) if alt_m else 0,
                "velocity_ms": vel_ms,
                "velocity_kts": round(vel_ms * 1.94384, 1) if vel_ms else 0,
                "heading": sv[10] or 0,
                "on_ground": bool(sv[8]),
                "timestamp": sv[3] or int(datetime.now(timezone.utc).timestamp()),
                "demo_mode": False,
            })

        return results

    async def _fetch_faa_tfrs(self) -> list[dict[str, Any]]:
        """Attempt to scrape active TFRs from FAA. Best-effort."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(FAA_TFR_URL, headers={
                "User-Agent": "OSIRIS/1.0 intelligence-monitor"
            })
            resp.raise_for_status()
            html = resp.text

        # Basic parsing: look for TFR entries (the FAA page is HTML tables)
        # This is best-effort; the page structure may change
        tfr_signals: list[dict[str, Any]] = []
        # Look for common TFR patterns in HTML text
        import re
        tfr_matches = re.findall(
            r'(?:FDC\s+\d+/\d+|NOTAM\s+\d+/\d+).*?(?=FDC|NOTAM|$)',
            html,
            re.DOTALL | re.IGNORECASE,
        )

        for i, match in enumerate(tfr_matches[:10]):  # Cap at 10 TFRs
            clean = re.sub(r'<[^>]+>', ' ', match).strip()[:500]
            if clean:
                tfr_signals.append({
                    "type": "tfr",
                    "summary": clean,
                    "severity": 2,
                    "timestamp": int(datetime.now(timezone.utc).timestamp()),
                })

        return tfr_signals

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for item in raw_data:
            # Handle TFR signals separately
            if item.get("type") == "tfr":
                signals.append({
                    "module": "flights",
                    "category": "faa_tfr",
                    "severity": item.get("severity", 2),
                    "location": "",
                    "lat": None,
                    "lon": None,
                    "timestamp": now,
                    "summary": f"FAA TFR: {item.get('summary', 'Unknown restriction')}",
                    "raw_data": item,
                    "entity_ids": [],
                    "feed_source": "faa_flights",
                })
                continue

            # Flight data
            lat = item.get("lat")
            lon = item.get("lon")
            if lat is None or lon is None:
                continue
            try:
                lat = float(lat)
                lon = float(lon)
            except (ValueError, TypeError):
                continue

            callsign = item.get("callsign", "")
            icao24 = item.get("icao24", "")
            origin = item.get("origin_country", "United States")
            alt_ft = float(item.get("altitude_ft") or 0)
            vel_kts = float(item.get("velocity_kts") or 0)
            heading = float(item.get("heading") or 0)
            on_ground = bool(item.get("on_ground", False))

            label = callsign if callsign else icao24
            status = "on ground" if on_ground else f"FL{int(alt_ft / 100):03d}"
            demo_tag = " [DEMO]" if item.get("demo_mode") else ""

            summary = (
                f"FAA Track: {label} ({origin}) at ({lat:.4f}, {lon:.4f}) "
                f"{status} {vel_kts:.0f}kts hdg {heading:.0f}{demo_tag}"
            )

            raw = {
                "icao24": icao24,
                "callsign": callsign,
                "origin_country": origin,
                "latitude": lat,
                "longitude": lon,
                "altitude_ft": round(alt_ft, 0),
                "altitude_m": round(alt_ft * 0.3048, 1),
                "velocity_kts": round(vel_kts, 1),
                "heading_deg": round(heading, 1),
                "on_ground": on_ground,
                "demo_mode": item.get("demo_mode", False),
            }
            # Add optional airline/routing info from demo mode
            if item.get("airline"):
                raw["airline"] = item["airline"]
            if item.get("origin_airport"):
                raw["origin_airport"] = item["origin_airport"]
            if item.get("dest_airport"):
                raw["dest_airport"] = item["dest_airport"]

            signals.append({
                "module": "flights",
                "category": "ads_b_faa",
                "severity": 1,
                "location": f"{lat:.4f},{lon:.4f}",
                "lat": lat,
                "lon": lon,
                "timestamp": now,
                "summary": summary,
                "raw_data": raw,
                "entity_ids": [],
                "feed_source": "faa_flights",
            })

        return signals
