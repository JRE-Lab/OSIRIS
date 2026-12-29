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

OPENSKY_API_URL = "https://opensky-network.org/api/states/all"


# ──────────────────────────────────────────────
# Demo Aircraft Definitions
# ──────────────────────────────────────────────

_DEMO_CALLSIGNS = [
    "UAL123", "DAL456", "AAL789", "BAW100", "DLH200",
    "AFR300", "KLM400", "SIA500", "QFA600", "ANA700",
    "JAL800", "CPA900", "THY101", "UAE202", "QTR303",
    "SWR404", "ACA505", "VIR606", "RYR707", "EZY808",
    "FDX901", "UPS102", "GTI203", "CLX304", "ADB405",
    "N172SP", "N8431F", "FORTE12", "RCH501", "DUKE41",
]

_ORIGIN_COUNTRIES = [
    "United States", "United Kingdom", "Germany", "France", "Netherlands",
    "Singapore", "Australia", "Japan", "China", "Canada",
    "United Arab Emirates", "Qatar", "Switzerland", "Turkey", "Ireland",
    "Italy", "Spain", "South Korea", "Brazil", "India",
    "Thailand", "Mexico", "Sweden", "Norway", "Belgium",
    "Israel", "Saudi Arabia", "New Zealand", "Chile", "South Africa",
]

# Major air corridors: (lat, lon, heading, altitude_ft)
_AIR_CORRIDORS: list[dict[str, Any]] = [
    {"name": "North Atlantic Track", "lat": 52.0, "lon": -30.0, "heading": 270, "alt_ft": 37000},
    {"name": "North Atlantic Track East", "lat": 54.0, "lon": -15.0, "heading": 90, "alt_ft": 39000},
    {"name": "Pacific Crossing West", "lat": 35.0, "lon": -160.0, "heading": 270, "alt_ft": 41000},
    {"name": "Pacific Crossing East", "lat": 40.0, "lon": 170.0, "heading": 90, "alt_ft": 35000},
    {"name": "Europe-Asia Silk Road", "lat": 45.0, "lon": 60.0, "heading": 90, "alt_ft": 38000},
    {"name": "US East Coast Corridor", "lat": 38.0, "lon": -77.0, "heading": 30, "alt_ft": 33000},
    {"name": "US West Coast Corridor", "lat": 37.0, "lon": -122.0, "heading": 170, "alt_ft": 28000},
    {"name": "European Hub", "lat": 50.0, "lon": 5.0, "heading": 120, "alt_ft": 32000},
    {"name": "Middle East Hub", "lat": 25.0, "lon": 55.0, "heading": 315, "alt_ft": 40000},
    {"name": "SE Asia Corridor", "lat": 10.0, "lon": 105.0, "heading": 45, "alt_ft": 36000},
    {"name": "South America East", "lat": -23.0, "lon": -43.0, "heading": 180, "alt_ft": 34000},
    {"name": "Africa Overfly", "lat": 5.0, "lon": 20.0, "heading": 350, "alt_ft": 38000},
    {"name": "Kangaroo Route", "lat": -20.0, "lon": 115.0, "heading": 210, "alt_ft": 42000},
    {"name": "Trans-Siberian", "lat": 60.0, "lon": 90.0, "heading": 90, "alt_ft": 37000},
    {"name": "Caribbean", "lat": 18.0, "lon": -70.0, "heading": 140, "alt_ft": 30000},
]


class _DemoAircraftState:
    """Internal state for a single demo aircraft."""

    def __init__(
        self,
        icao24: str,
        callsign: str,
        origin_country: str,
        lat: float,
        lon: float,
        altitude_m: float,
        velocity_ms: float,
        heading: float,
        on_ground: bool,
    ) -> None:
        self.icao24 = icao24
        self.callsign = callsign
        self.origin_country = origin_country
        self.lat = lat
        self.lon = lon
        self.altitude_m = altitude_m
        self.velocity_ms = velocity_ms
        self.heading = heading
        self.on_ground = on_ground

    def tick(self) -> dict[str, Any]:
        """Advance aircraft position and return state dict."""
        if not self.on_ground:
            # Small heading variation
            self.heading = (self.heading + random.uniform(-1.5, 1.5)) % 360
            # Small speed variation
            self.velocity_ms = max(50.0, self.velocity_ms + random.uniform(-2.0, 2.0))
            # Small altitude variation
            self.altitude_m += random.uniform(-30.0, 30.0)
            self.altitude_m = max(300.0, min(15000.0, self.altitude_m))

            # Move: ~60 seconds of travel
            dist_km = self.velocity_ms * 60.0 / 1000.0
            dist_deg = dist_km / 111.0  # rough km per degree
            dlat = dist_deg * math.cos(math.radians(self.heading))
            dlon = dist_deg * math.sin(math.radians(self.heading)) / max(
                math.cos(math.radians(self.lat)), 0.01
            )

            self.lat = max(-85.0, min(85.0, self.lat + dlat))
            self.lon = ((self.lon + dlon + 180.0) % 360.0) - 180.0

        return {
            "icao24": self.icao24,
            "callsign": self.callsign,
            "origin_country": self.origin_country,
            "lat": round(self.lat, 6),
            "lon": round(self.lon, 6),
            "altitude_m": round(self.altitude_m, 1),
            "velocity_ms": round(self.velocity_ms, 1),
            "heading": round(self.heading % 360, 1),
            "on_ground": self.on_ground,
            "timestamp": int(datetime.now(timezone.utc).timestamp()),
        }


def _build_demo_aircraft(count: int = 30) -> list[_DemoAircraftState]:
    """Generate realistic demo aircraft across major air corridors."""
    aircraft: list[_DemoAircraftState] = []

    for i in range(count):
        corridor = _AIR_CORRIDORS[i % len(_AIR_CORRIDORS)]

        # Generate random ICAO24 hex address (6 hex chars)
        icao24 = f"{random.randint(0x000001, 0xFFFFFF):06x}"
        callsign = _DEMO_CALLSIGNS[i % len(_DEMO_CALLSIGNS)]
        country = _ORIGIN_COUNTRIES[i % len(_ORIGIN_COUNTRIES)]

        alt_ft = corridor["alt_ft"] + random.randint(-2000, 2000)
        alt_m = alt_ft * 0.3048

        # Typical cruise speed 220-260 m/s (430-505 kts)
        velocity = random.uniform(210.0, 270.0)

        aircraft.append(_DemoAircraftState(
            icao24=icao24,
            callsign=callsign,
            origin_country=country,
            lat=corridor["lat"] + random.uniform(-3.0, 3.0),
            lon=corridor["lon"] + random.uniform(-5.0, 5.0),
            altitude_m=alt_m,
            velocity_ms=velocity,
            heading=corridor["heading"] + random.uniform(-10, 10),
            on_ground=False,
        ))

    return aircraft


# ──────────────────────────────────────────────
# OpenSky Feed
# ──────────────────────────────────────────────

class OpenSkyFeed(BaseFeed):
    """OpenSky Network ADS-B aircraft tracking feed.

    Primary: OpenSky REST API (free, no key needed for basic access).
    Fallback: generates realistic demo aircraft data when API is unavailable.
    """

    name = "opensky"
    interval_seconds = 60

    def __init__(self) -> None:
        super().__init__()
        self._username: str = settings.opensky_username
        self._password: str = settings.opensky_password
        self._demo_aircraft: list[_DemoAircraftState] | None = None
        self._demo_mode: bool = False

    def _ensure_demo_aircraft(self) -> list[_DemoAircraftState]:
        if self._demo_aircraft is None:
            self._demo_aircraft = _build_demo_aircraft(30)
            logger.info("OpenSky feed: initialized demo fleet with %d aircraft", len(self._demo_aircraft))
        return self._demo_aircraft

    async def fetch(self) -> list[dict[str, Any]]:
        try:
            states = await self._fetch_live()
            self._demo_mode = self.is_sample = False
            return states
        except Exception:
            logger.warning("OpenSky API unavailable, falling back to demo data")

        # Demo / fallback
        self._demo_mode = True
        self.is_sample = True
        fleet = self._ensure_demo_aircraft()
        return [a.tick() for a in fleet]

    async def _fetch_live(self) -> list[dict[str, Any]]:
        """Fetch from OpenSky Network REST API."""
        auth = None
        if self._username and self._password:
            auth = (self._username, self._password)

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(OPENSKY_API_URL, auth=auth)
            resp.raise_for_status()
            data = resp.json()

        # OpenSky returns {"time": ..., "states": [[icao24, callsign, origin, ...], ...]}
        raw_states = data.get("states") or []
        results: list[dict[str, Any]] = []

        for sv in raw_states:
            if not isinstance(sv, list) or len(sv) < 17:
                continue
            # Filter out aircraft with no position
            if sv[5] is None or sv[6] is None:
                continue

            results.append({
                "icao24": sv[0] or "",
                "callsign": (sv[1] or "").strip(),
                "origin_country": sv[2] or "",
                "lat": sv[6],
                "lon": sv[5],
                "altitude_m": sv[7] if sv[7] is not None else (sv[13] or 0),
                "velocity_ms": sv[9] or 0,
                "heading": sv[10] or 0,
                "on_ground": bool(sv[8]),
                "timestamp": sv[3] or int(datetime.now(timezone.utc).timestamp()),
            })

        return results

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signals: list[dict[str, Any]] = []
        now = datetime.now(timezone.utc)

        for ac in raw_data:
            lat = ac.get("lat")
            lon = ac.get("lon")

            if lat is None or lon is None:
                continue

            try:
                lat = float(lat)
                lon = float(lon)
            except (ValueError, TypeError):
                continue

            icao24 = ac.get("icao24", "")
            callsign = ac.get("callsign", "")
            origin = ac.get("origin_country", "")
            alt_m = float(ac.get("altitude_m") or 0)
            vel_ms = float(ac.get("velocity_ms") or 0)
            heading = float(ac.get("heading") or 0)
            on_ground = bool(ac.get("on_ground", False))

            alt_ft = alt_m / 0.3048 if alt_m else 0
            vel_kts = vel_ms * 1.94384 if vel_ms else 0

            label = callsign if callsign else icao24
            status = "on ground" if on_ground else f"FL{int(alt_ft / 100):03d}"
            summary = f"Aircraft {label} ({origin}) at ({lat:.4f}, {lon:.4f}) {status}"

            signals.append({
                "module": "flights",
                "category": "ads_b",
                "severity": 1,
                "location": f"{lat:.4f},{lon:.4f}",
                "lat": lat,
                "lon": lon,
                "timestamp": now,
                "summary": summary,
                "raw_data": {
                    "icao24": icao24,
                    "callsign": callsign,
                    "origin_country": origin,
                    "latitude": lat,
                    "longitude": lon,
                    "altitude_m": round(alt_m, 1),
                    "altitude_ft": round(alt_ft, 0),
                    "velocity_ms": round(vel_ms, 1),
                    "velocity_kts": round(vel_kts, 1),
                    "heading_deg": round(heading, 1),
                    "on_ground": on_ground,
                    "demo_mode": self._demo_mode,
                },
                "entity_ids": [],
                "feed_source": "opensky",
            })

        return signals
