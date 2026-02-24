"""ORBAT (Order of Battle) capability assessment with confidence tracking.

Provides CRUD operations for maintaining a capability matrix of military
and paramilitary units.  Each capability entry carries a confidence level
(0-1) that decays over time and is boosted by corroborating intelligence.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


# ── enums ─────────────────────────────────────────

class CapabilityDomain(str, Enum):
    """Broad capability domains."""
    GROUND = "ground"
    AIR = "air"
    NAVAL = "naval"
    CYBER = "cyber"
    SPACE = "space"
    CBRN = "cbrn"          # chemical, biological, radiological, nuclear
    LOGISTICS = "logistics"
    C2 = "c2"              # command & control
    ISR = "isr"            # intelligence, surveillance, reconnaissance
    EW = "ew"              # electronic warfare


class ReadinessLevel(str, Enum):
    """Assessed readiness of a unit or capability."""
    FULL = "full"
    DEGRADED = "degraded"
    LIMITED = "limited"
    NON_OPERATIONAL = "non_operational"
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    """Human-readable confidence bucket."""
    CONFIRMED = "confirmed"       # >= 0.85
    PROBABLE = "probable"         # >= 0.65
    POSSIBLE = "possible"         # >= 0.40
    DOUBTFUL = "doubtful"         # >= 0.20
    UNCONFIRMED = "unconfirmed"   # < 0.20


# ── data structures ───────────────────────────────

@dataclass
class CapabilityEntry:
    """A single capability record for a unit."""
    entry_id: str
    unit_id: str
    unit_name: str
    domain: CapabilityDomain
    capability: str          # e.g. "T-72B3 MBT", "S-400 SAM", "Ka-52 attack helo"
    quantity: int | None = None
    readiness: ReadinessLevel = ReadinessLevel.UNKNOWN
    confidence: float = 0.5  # 0.0 - 1.0
    last_confirmed: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    sources: list[str] = field(default_factory=list)
    notes: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def confidence_level(self) -> ConfidenceLevel:
        if self.confidence >= 0.85:
            return ConfidenceLevel.CONFIRMED
        if self.confidence >= 0.65:
            return ConfidenceLevel.PROBABLE
        if self.confidence >= 0.40:
            return ConfidenceLevel.POSSIBLE
        if self.confidence >= 0.20:
            return ConfidenceLevel.DOUBTFUL
        return ConfidenceLevel.UNCONFIRMED


@dataclass
class UnitProfile:
    """Aggregated capability profile for a unit."""
    unit_id: str
    unit_name: str
    capabilities: list[CapabilityEntry] = field(default_factory=list)
    overall_readiness: ReadinessLevel = ReadinessLevel.UNKNOWN
    avg_confidence: float = 0.0
    domain_summary: dict[str, int] = field(default_factory=dict)


# ── capability matrix ─────────────────────────────

class CapabilityMatrix:
    """In-memory ORBAT capability store with confidence tracking.

    Supports CRUD, confidence decay, and corroboration boosts.
    """

    def __init__(
        self,
        *,
        decay_rate_per_day: float = 0.02,
        corroboration_boost: float = 0.10,
    ) -> None:
        """
        Parameters
        ----------
        decay_rate_per_day:
            Daily linear confidence decay for entries not re-confirmed.
        corroboration_boost:
            Confidence bump when an entry is corroborated by new intel.
        """
        self.decay_rate_per_day = decay_rate_per_day
        self.corroboration_boost = corroboration_boost
        self._entries: dict[str, CapabilityEntry] = {}
        # Index: unit_id -> set of entry_ids
        self._unit_index: dict[str, set[str]] = {}

    # ── CREATE ────────────────────────────────────

    def add_capability(
        self,
        unit_id: str,
        unit_name: str,
        domain: CapabilityDomain | str,
        capability: str,
        *,
        quantity: int | None = None,
        readiness: ReadinessLevel | str = ReadinessLevel.UNKNOWN,
        confidence: float = 0.5,
        sources: list[str] | None = None,
        notes: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> CapabilityEntry:
        """Add a capability entry to the matrix."""
        if isinstance(domain, str):
            domain = CapabilityDomain(domain)
        if isinstance(readiness, str):
            readiness = ReadinessLevel(readiness)

        entry_id = uuid.uuid4().hex[:12]
        entry = CapabilityEntry(
            entry_id=entry_id,
            unit_id=unit_id,
            unit_name=unit_name,
            domain=domain,
            capability=capability,
            quantity=quantity,
            readiness=readiness,
            confidence=max(0.0, min(1.0, confidence)),
            sources=sources or [],
            notes=notes,
            metadata=metadata or {},
        )
        self._entries[entry_id] = entry
        self._unit_index.setdefault(unit_id, set()).add(entry_id)
        return entry

    # ── READ ──────────────────────────────────────

    def get_entry(self, entry_id: str) -> CapabilityEntry | None:
        return self._entries.get(entry_id)

    def get_unit_capabilities(self, unit_id: str) -> list[CapabilityEntry]:
        entry_ids = self._unit_index.get(unit_id, set())
        return [self._entries[eid] for eid in entry_ids if eid in self._entries]

    def get_unit_profile(self, unit_id: str) -> UnitProfile | None:
        caps = self.get_unit_capabilities(unit_id)
        if not caps:
            return None

        unit_name = caps[0].unit_name

        domain_summary: dict[str, int] = {}
        for c in caps:
            domain_summary[c.domain.value] = domain_summary.get(c.domain.value, 0) + 1

        avg_conf = sum(c.confidence for c in caps) / len(caps) if caps else 0.0

        # Overall readiness: worst-case across capabilities
        readiness_order = [
            ReadinessLevel.NON_OPERATIONAL,
            ReadinessLevel.LIMITED,
            ReadinessLevel.DEGRADED,
            ReadinessLevel.FULL,
        ]
        known_readiness = [c.readiness for c in caps if c.readiness != ReadinessLevel.UNKNOWN]
        if known_readiness:
            overall = min(known_readiness, key=lambda r: readiness_order.index(r) if r in readiness_order else -1)
        else:
            overall = ReadinessLevel.UNKNOWN

        return UnitProfile(
            unit_id=unit_id,
            unit_name=unit_name,
            capabilities=caps,
            overall_readiness=overall,
            avg_confidence=round(avg_conf, 4),
            domain_summary=domain_summary,
        )

    def search_by_domain(self, domain: CapabilityDomain | str) -> list[CapabilityEntry]:
        if isinstance(domain, str):
            domain = CapabilityDomain(domain)
        return [e for e in self._entries.values() if e.domain == domain]

    def search_by_capability(self, keyword: str) -> list[CapabilityEntry]:
        kw = keyword.lower()
        return [e for e in self._entries.values() if kw in e.capability.lower()]

    # ── UPDATE ────────────────────────────────────

    def update_entry(
        self,
        entry_id: str,
        *,
        quantity: int | None = None,
        readiness: ReadinessLevel | str | None = None,
        confidence: float | None = None,
        notes: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> CapabilityEntry | None:
        """Update fields on an existing entry."""
        entry = self._entries.get(entry_id)
        if entry is None:
            return None

        if quantity is not None:
            entry.quantity = quantity
        if readiness is not None:
            entry.readiness = ReadinessLevel(readiness) if isinstance(readiness, str) else readiness
        if confidence is not None:
            entry.confidence = max(0.0, min(1.0, confidence))
        if notes is not None:
            entry.notes = notes
        if metadata is not None:
            entry.metadata.update(metadata)

        entry.last_confirmed = datetime.now(timezone.utc)
        return entry

    def corroborate(self, entry_id: str, source: str = "") -> CapabilityEntry | None:
        """Boost confidence for an entry that has been corroborated.

        Adds the corroboration_boost (capped at 1.0) and updates
        last_confirmed timestamp.
        """
        entry = self._entries.get(entry_id)
        if entry is None:
            return None

        entry.confidence = min(1.0, entry.confidence + self.corroboration_boost)
        entry.last_confirmed = datetime.now(timezone.utc)
        if source:
            entry.sources.append(source)
        return entry

    def apply_confidence_decay(self) -> int:
        """Apply time-based confidence decay to all entries.

        Computes days since last_confirmed and reduces confidence by
        ``decay_rate_per_day * elapsed_days``.

        Returns
        -------
        Number of entries whose confidence was reduced.
        """
        now = datetime.now(timezone.utc)
        decayed_count = 0

        for entry in self._entries.values():
            elapsed = (now - entry.last_confirmed).total_seconds() / 86400.0
            if elapsed <= 0:
                continue
            decay = self.decay_rate_per_day * elapsed
            new_conf = max(0.0, entry.confidence - decay)
            if new_conf < entry.confidence:
                entry.confidence = round(new_conf, 4)
                decayed_count += 1

        return decayed_count

    # ── DELETE ────────────────────────────────────

    def remove_entry(self, entry_id: str) -> bool:
        entry = self._entries.pop(entry_id, None)
        if entry is None:
            return False
        unit_set = self._unit_index.get(entry.unit_id)
        if unit_set:
            unit_set.discard(entry_id)
        return True

    def remove_unit(self, unit_id: str) -> int:
        """Remove all capability entries for a unit. Returns count removed."""
        entry_ids = self._unit_index.pop(unit_id, set())
        for eid in entry_ids:
            self._entries.pop(eid, None)
        return len(entry_ids)

    # ── introspection ─────────────────────────────

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    @property
    def unit_count(self) -> int:
        return len(self._unit_index)

    def all_unit_ids(self) -> list[str]:
        return list(self._unit_index.keys())

    def low_confidence_entries(self, threshold: float = 0.3) -> list[CapabilityEntry]:
        """Return entries below the confidence threshold (need re-confirmation)."""
        return [e for e in self._entries.values() if e.confidence < threshold]
