"""SIGINT frequency band detection and service identification.

Ported from sigint-signals-analysis-lab.  Maps observed frequencies to
known radio service bands and provides utilities for scanning, alerting
on unexpected emissions, and cataloguing intercepted signals.

Supported service bands (MHz):

| Band                | Low (MHz)  | High (MHz)  | Service              |
|---------------------|------------|-------------|----------------------|
| FM Broadcast        |   87.5     |  108.0      | Commercial FM radio  |
| Airband             |  108.0     |  137.0      | Civil aviation comms |
| Amateur VHF (2m)    |  144.0     |  148.0      | Ham radio 2-metre    |
| Marine VHF          |  156.0     |  162.55     | Maritime comms       |
| NOAA Weather        |  162.4     |  162.55     | NOAA weather radio   |
| AIS (Ch. 1)        |  161.975   |  161.975    | Ship AIS tracking    |
| AIS (Ch. 2)        |  162.025   |  162.025    | Ship AIS tracking    |
| Military Airband    |  225.0     |  400.0      | Military air UHF     |
| EPIRB               |  406.0     |  406.1      | Emergency beacons    |
| Amateur UHF (70cm)  |  420.0     |  450.0      | Ham radio 70-cm      |
| ADS-B (1090 ES)     | 1090.0     | 1090.0      | Aircraft transponder |
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ── band definitions ──────────────────────────────

@dataclass(frozen=True)
class ServiceBand:
    """A known radio service frequency band."""
    name: str
    low_mhz: float
    high_mhz: float
    service: str
    priority: int = 0  # higher = checked first (for overlapping bands)


# Ordered by priority descending (narrow / specialised bands first)
SERVICE_BANDS: list[ServiceBand] = [
    # Narrow / point-frequency bands (highest priority)
    ServiceBand("ADS-B",          1090.0,   1090.0,   "Aircraft transponder (1090 ES)",  priority=100),
    ServiceBand("EPIRB",           406.0,    406.1,   "Emergency position beacon",       priority=90),
    ServiceBand("AIS Ch.1",        161.975,  161.975,  "Automatic Identification System", priority=85),
    ServiceBand("AIS Ch.2",        162.025,  162.025,  "Automatic Identification System", priority=85),
    ServiceBand("NOAA Weather",    162.4,    162.55,   "NOAA weather radio",              priority=80),

    # Wider service bands
    ServiceBand("Marine VHF",      156.0,    162.55,   "Maritime communications",         priority=50),
    ServiceBand("Amateur VHF",     144.0,    148.0,    "Amateur radio 2-metre band",      priority=40),
    ServiceBand("Amateur UHF",     420.0,    450.0,    "Amateur radio 70-cm band",        priority=40),
    ServiceBand("Military Air",    225.0,    400.0,    "Military airband UHF",            priority=30),
    ServiceBand("Airband",         108.0,    137.0,    "Civil aviation VHF",              priority=20),
    ServiceBand("FM Broadcast",     87.5,    108.0,    "Commercial FM broadcast",         priority=10),
]

# Pre-sort by priority descending for matching
_BANDS_BY_PRIORITY = sorted(SERVICE_BANDS, key=lambda b: b.priority, reverse=True)

# Tolerance for point-frequency matching (MHz)
_POINT_FREQ_TOLERANCE: float = 0.05


# ── data structures ───────────────────────────────

@dataclass
class BandMatch:
    """Result of identifying a frequency against known bands."""
    frequency_mhz: float
    matched: bool
    band: ServiceBand | None = None
    band_name: str = ""
    service: str = ""


@dataclass
class SignalDetection:
    """A detected signal with band identification and metadata."""
    frequency_mhz: float
    power_dbm: float = 0.0
    bandwidth_khz: float = 0.0
    timestamp: str = ""
    band_match: BandMatch | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


# ── detection functions ───────────────────────────

def identify_band(frequency_mhz: float) -> BandMatch:
    """Identify which service band a frequency belongs to.

    Parameters
    ----------
    frequency_mhz:
        Frequency in megahertz.

    Returns
    -------
    BandMatch with the highest-priority matching band, or unmatched
    if no band contains the frequency.
    """
    for band in _BANDS_BY_PRIORITY:
        # Point-frequency bands: use tolerance
        if band.low_mhz == band.high_mhz:
            if abs(frequency_mhz - band.low_mhz) <= _POINT_FREQ_TOLERANCE:
                return BandMatch(
                    frequency_mhz=frequency_mhz,
                    matched=True,
                    band=band,
                    band_name=band.name,
                    service=band.service,
                )
        else:
            if band.low_mhz <= frequency_mhz <= band.high_mhz:
                return BandMatch(
                    frequency_mhz=frequency_mhz,
                    matched=True,
                    band=band,
                    band_name=band.name,
                    service=band.service,
                )

    return BandMatch(frequency_mhz=frequency_mhz, matched=False)


def identify_bands_batch(
    frequencies_mhz: list[float],
) -> list[BandMatch]:
    """Identify bands for multiple frequencies."""
    return [identify_band(f) for f in frequencies_mhz]


def detect_signals(
    observations: list[dict[str, Any]],
) -> list[SignalDetection]:
    """Process raw signal observations into identified detections.

    Parameters
    ----------
    observations:
        Each dict should contain:
        - ``frequency_mhz`` (float) -- required
        - ``power_dbm`` (float) -- signal strength (optional)
        - ``bandwidth_khz`` (float) -- observed bandwidth (optional)
        - ``timestamp`` (str) -- ISO-8601 (optional)

    Returns
    -------
    List of SignalDetection with band identification attached.
    """
    results: list[SignalDetection] = []
    for obs in observations:
        freq = float(obs.get("frequency_mhz", 0.0))
        if freq <= 0:
            continue

        band_match = identify_band(freq)

        results.append(SignalDetection(
            frequency_mhz=freq,
            power_dbm=float(obs.get("power_dbm", 0.0)),
            bandwidth_khz=float(obs.get("bandwidth_khz", 0.0)),
            timestamp=str(obs.get("timestamp", "")),
            band_match=band_match,
            metadata={k: v for k, v in obs.items()
                      if k not in {"frequency_mhz", "power_dbm", "bandwidth_khz", "timestamp"}},
        ))

    return results


def find_unknown_signals(
    observations: list[dict[str, Any]],
) -> list[SignalDetection]:
    """Return only signals that do NOT match any known service band.

    Useful for anomaly detection and finding potential clandestine
    transmissions.
    """
    detections = detect_signals(observations)
    return [d for d in detections if d.band_match is not None and not d.band_match.matched]


def get_band_by_name(name: str) -> ServiceBand | None:
    """Look up a service band by name (case-insensitive)."""
    name_lower = name.lower()
    for band in SERVICE_BANDS:
        if band.name.lower() == name_lower:
            return band
    return None


def list_all_bands() -> list[dict[str, Any]]:
    """Return all known service bands as serialisable dicts."""
    return [
        {
            "name": b.name,
            "low_mhz": b.low_mhz,
            "high_mhz": b.high_mhz,
            "service": b.service,
            "priority": b.priority,
        }
        for b in SERVICE_BANDS
    ]
