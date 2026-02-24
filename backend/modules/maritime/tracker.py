from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────

@dataclass
class VesselPosition:
    """Single vessel position report derived from AIS data."""

    mmsi: int
    name: str = ""
    lat: float = 0.0
    lon: float = 0.0
    course: float = 0.0        # Course over ground (degrees)
    speed: float = 0.0         # Speed over ground (knots)
    heading: float = 0.0       # True heading (degrees)
    ship_type: str = "unknown" # cargo|tanker|passenger|fishing|tug|military|pleasure|unknown
    destination: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    flag_country: str = ""


@dataclass
class AnomalyAlert:
    """Anomaly detected during vessel tracking analysis."""

    mmsi: int
    vessel_name: str
    alert_type: str       # speed_change|ais_gap|restricted_area|course_change
    description: str
    risk_score: float     # 0-100
    risk_tier: str        # low|medium|high|critical
    lat: float = 0.0
    lon: float = 0.0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    details: dict[str, Any] = field(default_factory=dict)


# ──────────────────────────────────────────────
# AIS Decoder
# ──────────────────────────────────────────────

class AISDecoder:
    """Simplified AIS message decoder.

    Parses dictionary-based AIS data into VesselPosition objects.
    This handles the common JSON formats returned by AIS data providers
    (AISHub, MarineTraffic, VesselFinder, etc.) rather than raw NMEA.
    """

    # Ship type code mapping (ITU-R M.1371 Table 50)
    SHIP_TYPE_MAP: dict[int, str] = {
        0: "unknown",
        # 20-29: Wing in ground
        30: "fishing",
        31: "tug", 32: "tug",
        33: "dredger",
        35: "military",
        36: "pleasure", 37: "pleasure",
        # 40-49: High speed craft
        50: "pilot",
        51: "search_rescue",
        52: "tug",
        # 60-69: Passenger
        60: "passenger", 61: "passenger", 62: "passenger",
        63: "passenger", 64: "passenger", 65: "passenger",
        66: "passenger", 67: "passenger", 68: "passenger", 69: "passenger",
        # 70-79: Cargo
        70: "cargo", 71: "cargo", 72: "cargo",
        73: "cargo", 74: "cargo", 75: "cargo",
        76: "cargo", 77: "cargo", 78: "cargo", 79: "cargo",
        # 80-89: Tanker
        80: "tanker", 81: "tanker", 82: "tanker",
        83: "tanker", 84: "tanker", 85: "tanker",
        86: "tanker", 87: "tanker", 88: "tanker", 89: "tanker",
    }

    @classmethod
    def decode_ship_type(cls, type_code: int) -> str:
        """Convert numeric AIS ship type to human-readable string."""
        if type_code in cls.SHIP_TYPE_MAP:
            return cls.SHIP_TYPE_MAP[type_code]
        if 20 <= type_code <= 29:
            return "wig"
        if 40 <= type_code <= 49:
            return "hsc"
        return "unknown"

    @classmethod
    def parse(cls, data: dict[str, Any]) -> VesselPosition | None:
        """Parse a dict of AIS fields into a VesselPosition.

        Handles multiple field-name conventions from different providers.
        Returns None if the data lacks the minimum required fields (MMSI, lat, lon).
        """
        mmsi = data.get("mmsi") or data.get("MMSI")
        if mmsi is None:
            return None

        try:
            mmsi = int(mmsi)
        except (ValueError, TypeError):
            return None

        lat = data.get("lat") or data.get("LAT") or data.get("latitude")
        lon = data.get("lon") or data.get("LON") or data.get("longitude")

        if lat is None or lon is None:
            return None

        try:
            lat = float(lat)
            lon = float(lon)
        except (ValueError, TypeError):
            return None

        # Validate coordinate ranges
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            return None

        # Parse optional numeric fields with safe fallbacks
        def _float(key: str, *alt_keys: str, default: float = 0.0) -> float:
            for k in (key, *alt_keys):
                val = data.get(k)
                if val is not None:
                    try:
                        return float(val)
                    except (ValueError, TypeError):
                        continue
            return default

        # Ship type: can be int code or string
        raw_type = data.get("ship_type") or data.get("SHIPTYPE") or data.get("type") or 0
        if isinstance(raw_type, int):
            ship_type = cls.decode_ship_type(raw_type)
        elif isinstance(raw_type, str) and raw_type.isdigit():
            ship_type = cls.decode_ship_type(int(raw_type))
        elif isinstance(raw_type, str):
            ship_type = raw_type.lower()
        else:
            ship_type = "unknown"

        # Timestamp
        ts_raw = data.get("timestamp") or data.get("TIMESTAMP") or data.get("time")
        if isinstance(ts_raw, datetime):
            timestamp = ts_raw if ts_raw.tzinfo else ts_raw.replace(tzinfo=timezone.utc)
        elif isinstance(ts_raw, (int, float)):
            timestamp = datetime.fromtimestamp(ts_raw, tz=timezone.utc)
        elif isinstance(ts_raw, str):
            try:
                timestamp = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
            except ValueError:
                timestamp = datetime.now(timezone.utc)
        else:
            timestamp = datetime.now(timezone.utc)

        return VesselPosition(
            mmsi=mmsi,
            name=str(data.get("name") or data.get("NAME") or data.get("shipname") or ""),
            lat=lat,
            lon=lon,
            course=_float("course", "COG", "cog"),
            speed=_float("speed", "SOG", "sog"),
            heading=_float("heading", "HDG", "hdg"),
            ship_type=ship_type,
            destination=str(data.get("destination") or data.get("DESTINATION") or ""),
            timestamp=timestamp,
            flag_country=str(data.get("flag_country") or data.get("FLAG") or data.get("flag") or ""),
        )


# ──────────────────────────────────────────────
# Restricted Areas (simplified polygons as bboxes)
# ──────────────────────────────────────────────

RESTRICTED_AREAS: list[dict[str, Any]] = [
    {
        "name": "US Naval Station Norfolk",
        "west": -76.40, "south": 36.88, "east": -76.28, "north": 36.97,
        "type": "military",
    },
    {
        "name": "Strait of Hormuz - Exclusion Zone",
        "west": 56.0, "south": 26.0, "east": 57.0, "north": 27.0,
        "type": "conflict",
    },
    {
        "name": "Black Sea - Crimea Coast",
        "west": 33.0, "south": 44.0, "east": 36.5, "north": 45.5,
        "type": "conflict",
    },
    {
        "name": "South China Sea - Spratly Islands",
        "west": 111.0, "south": 7.0, "east": 117.0, "north": 12.0,
        "type": "disputed",
    },
    {
        "name": "Gulf of Guinea - Piracy Zone",
        "west": -1.0, "south": 0.0, "east": 8.0, "north": 6.0,
        "type": "piracy",
    },
]


# ──────────────────────────────────────────────
# Vessel Tracker
# ──────────────────────────────────────────────

class VesselTracker:
    """Maintains live vessel positions and detects maritime anomalies."""

    # Thresholds
    SPEED_CHANGE_THRESHOLD_KTS: float = 10.0   # Knot delta for speed anomaly
    AIS_GAP_THRESHOLD_MINUTES: float = 30.0    # Minutes with no update = "dark"
    COURSE_CHANGE_THRESHOLD_DEG: float = 60.0  # Degrees delta for course anomaly

    def __init__(self) -> None:
        self._vessels: dict[int, VesselPosition] = {}
        self._history: dict[int, list[VesselPosition]] = {}   # last N positions per MMSI
        self._max_history: int = 50

    # ── Position Updates ──────────────────────

    def update_position(self, data: dict[str, Any]) -> VesselPosition | None:
        """Parse and store a vessel position update.

        Returns the VesselPosition on success, or None if parsing failed.
        """
        pos = AISDecoder.parse(data)
        if pos is None:
            return None

        # Store previous position in history
        if pos.mmsi in self._vessels:
            hist = self._history.setdefault(pos.mmsi, [])
            hist.append(self._vessels[pos.mmsi])
            if len(hist) > self._max_history:
                hist[:] = hist[-self._max_history:]

        self._vessels[pos.mmsi] = pos
        return pos

    # ── Queries ───────────────────────────────

    def get_vessel(self, mmsi: int) -> VesselPosition | None:
        """Return the latest position for a single vessel."""
        return self._vessels.get(mmsi)

    def get_all_vessels(self) -> list[VesselPosition]:
        """Return latest position for every tracked vessel."""
        return list(self._vessels.values())

    def get_vessels_in_area(self, bbox: dict[str, float]) -> list[VesselPosition]:
        """Return vessels within a bounding box.

        bbox keys: west, south, east, north (all in decimal degrees).
        """
        west = bbox.get("west", -180.0)
        south = bbox.get("south", -90.0)
        east = bbox.get("east", 180.0)
        north = bbox.get("north", 90.0)

        results: list[VesselPosition] = []
        for v in self._vessels.values():
            if south <= v.lat <= north and west <= v.lon <= east:
                results.append(v)
        return results

    def vessel_count(self) -> int:
        return len(self._vessels)

    # ── Anomaly Detection ─────────────────────

    def detect_anomalies(self) -> list[AnomalyAlert]:
        """Run all anomaly checks against current vessel state.

        Returns a list of AnomalyAlert objects sorted by risk_score descending.
        """
        alerts: list[AnomalyAlert] = []
        now = datetime.now(timezone.utc)

        for mmsi, vessel in self._vessels.items():
            history = self._history.get(mmsi, [])

            # --- 1. Sudden Speed Change ---
            if history:
                prev = history[-1]
                speed_delta = abs(vessel.speed - prev.speed)
                if speed_delta >= self.SPEED_CHANGE_THRESHOLD_KTS:
                    risk = min(100.0, 30.0 + speed_delta * 3.0)
                    alerts.append(AnomalyAlert(
                        mmsi=mmsi,
                        vessel_name=vessel.name,
                        alert_type="speed_change",
                        description=(
                            f"Sudden speed change: {prev.speed:.1f} -> {vessel.speed:.1f} kts "
                            f"(delta {speed_delta:.1f} kts)"
                        ),
                        risk_score=risk,
                        risk_tier=self._risk_tier(risk),
                        lat=vessel.lat,
                        lon=vessel.lon,
                        timestamp=now,
                        details={
                            "previous_speed": prev.speed,
                            "current_speed": vessel.speed,
                            "delta_kts": speed_delta,
                        },
                    ))

            # --- 2. AIS Gap (vessel went dark) ---
            age_minutes = (now - vessel.timestamp).total_seconds() / 60.0
            if age_minutes >= self.AIS_GAP_THRESHOLD_MINUTES:
                risk = min(100.0, 40.0 + age_minutes * 0.5)
                alerts.append(AnomalyAlert(
                    mmsi=mmsi,
                    vessel_name=vessel.name,
                    alert_type="ais_gap",
                    description=(
                        f"AIS gap detected: no update for {age_minutes:.0f} minutes "
                        f"(last seen {vessel.timestamp.isoformat()})"
                    ),
                    risk_score=risk,
                    risk_tier=self._risk_tier(risk),
                    lat=vessel.lat,
                    lon=vessel.lon,
                    timestamp=now,
                    details={
                        "last_update": vessel.timestamp.isoformat(),
                        "gap_minutes": round(age_minutes, 1),
                    },
                ))

            # --- 3. Vessel in Restricted Area ---
            for area in RESTRICTED_AREAS:
                if (area["south"] <= vessel.lat <= area["north"]
                        and area["west"] <= vessel.lon <= area["east"]):
                    base_risk = {"military": 70.0, "conflict": 80.0,
                                 "piracy": 75.0, "disputed": 60.0}.get(area["type"], 50.0)
                    # Higher risk for certain ship types in military zones
                    if area["type"] == "military" and vessel.ship_type in ("cargo", "tanker", "fishing"):
                        base_risk += 15.0
                    risk = min(100.0, base_risk)
                    alerts.append(AnomalyAlert(
                        mmsi=mmsi,
                        vessel_name=vessel.name,
                        alert_type="restricted_area",
                        description=(
                            f"Vessel in restricted area: {area['name']} "
                            f"(zone type: {area['type']})"
                        ),
                        risk_score=risk,
                        risk_tier=self._risk_tier(risk),
                        lat=vessel.lat,
                        lon=vessel.lon,
                        timestamp=now,
                        details={
                            "area_name": area["name"],
                            "area_type": area["type"],
                            "ship_type": vessel.ship_type,
                        },
                    ))

            # --- 4. Unusual Course Change ---
            if history:
                prev = history[-1]
                course_delta = self._angle_delta(prev.course, vessel.course)
                if course_delta >= self.COURSE_CHANGE_THRESHOLD_DEG and vessel.speed > 2.0:
                    risk = min(100.0, 25.0 + course_delta * 0.8)
                    alerts.append(AnomalyAlert(
                        mmsi=mmsi,
                        vessel_name=vessel.name,
                        alert_type="course_change",
                        description=(
                            f"Unusual course change: {prev.course:.0f} -> {vessel.course:.0f} deg "
                            f"(delta {course_delta:.0f} deg) at {vessel.speed:.1f} kts"
                        ),
                        risk_score=risk,
                        risk_tier=self._risk_tier(risk),
                        lat=vessel.lat,
                        lon=vessel.lon,
                        timestamp=now,
                        details={
                            "previous_course": prev.course,
                            "current_course": vessel.course,
                            "delta_deg": course_delta,
                            "speed_kts": vessel.speed,
                        },
                    ))

        # Sort by risk descending
        alerts.sort(key=lambda a: a.risk_score, reverse=True)
        return alerts

    # ── Helpers ────────────────────────────────

    @staticmethod
    def _risk_tier(score: float) -> str:
        if score >= 80:
            return "critical"
        if score >= 60:
            return "high"
        if score >= 40:
            return "medium"
        return "low"

    @staticmethod
    def _angle_delta(a: float, b: float) -> float:
        """Smallest angular distance between two bearings (0-180)."""
        diff = abs(a - b) % 360
        return diff if diff <= 180 else 360 - diff
