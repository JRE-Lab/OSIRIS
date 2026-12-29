"""OFAC SDN (Specially Designated Nationals) sanctions list feed."""
from __future__ import annotations

import csv
import hashlib
import io
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# Treasury.gov public SDN CSV (no API key required)
SDN_CSV_URL = "https://www.treasury.gov/ofac/downloads/sdn.csv"

# SDN CSV columns:
# ent_num, SDN_Name, SDN_Type, Program, Title, Call_Sign,
# Vess_type, Tonnage, GRT, Vess_flag, Vess_owner, Remarks

# Programs considered high-risk for elevated severity
SDN_PROGRAMS_HIGH_RISK = {
    "SDGT", "IRAN", "SYRIA", "DPRK", "CYBER2",
    "RUSSIA-EO14024", "CHINA-MILITARY",
}


class OFACFeed(BaseFeed):
    """OFAC SDN sanctions list feed.

    Fetches the Specially Designated Nationals list from Treasury.gov
    (public CSV, no API key). Checks daily and only generates signals
    when the list content changes. On first run, emits a summary plus
    a capped set of high-risk entries rather than flooding 1000+ signals.
    """

    name = "ofac_sdn"
    interval_seconds = 86400  # Daily check
    enabled = True

    def __init__(self) -> None:
        super().__init__()
        self._last_hash: str = ""
        self._first_run: bool = True

    async def fetch(self) -> list[dict[str, Any]]:
        """Fetch SDN CSV from Treasury.gov and parse entries."""
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            resp = await client.get(SDN_CSV_URL)
            resp.raise_for_status()
            text = resp.text

        # Hash-based change detection
        current_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
        if current_hash == self._last_hash and not self._first_run:
            logger.info("OFAC SDN list unchanged (hash: %s)", current_hash)
            return []

        self._last_hash = current_hash
        was_first = self._first_run
        self._first_run = False

        # Parse CSV rows into entry dicts
        entries: list[dict[str, Any]] = []
        reader = csv.reader(io.StringIO(text))
        for row in reader:
            if len(row) < 3:
                continue
            try:
                entry: dict[str, Any] = {
                    "ent_num": row[0].strip(),
                    "name": row[1].strip(),
                    "sdn_type": row[2].strip(),
                    "program": row[3].strip() if len(row) > 3 else "",
                    "title": row[4].strip() if len(row) > 4 else "",
                    "call_sign": row[5].strip() if len(row) > 5 else "",
                    "vessel_type": row[6].strip() if len(row) > 6 else "",
                    "tonnage": row[7].strip() if len(row) > 7 else "",
                    "grt": row[8].strip() if len(row) > 8 else "",
                    "vessel_flag": row[9].strip() if len(row) > 9 else "",
                    "vessel_owner": row[10].strip() if len(row) > 10 else "",
                    "remarks": row[11].strip() if len(row) > 11 else "",
                    "is_first_run": was_first,
                }
                # Skip the end-of-file marker row
                if entry["name"] and entry["name"] != "-0-":
                    entries.append(entry)
            except (IndexError, ValueError):
                continue

        logger.info(
            "OFAC SDN: parsed %d entries (hash: %s, first_run: %s)",
            len(entries), current_hash, was_first,
        )
        return entries

    async def normalize(self, raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Normalize SDN entries into signals for finint and supply_chain."""
        if not raw_data:
            return []

        now = datetime.now(timezone.utc)
        signals: list[dict[str, Any]] = []
        is_first = raw_data[0].get("is_first_run", False)

        if is_first:
            signals.extend(self._build_first_run_signals(raw_data, now))
        else:
            signals.extend(self._build_update_signals(raw_data, now))

        logger.info("OFAC SDN: generated %d signals", len(signals))
        return signals

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_first_run_signals(
        self, entries: list[dict[str, Any]], now: datetime,
    ) -> list[dict[str, Any]]:
        """On first load, emit a summary + capped high-risk individual signals."""
        signals: list[dict[str, Any]] = []

        # Count by SDN type
        individuals = sum(1 for e in entries if e["sdn_type"] == "individual")
        entities = sum(1 for e in entries if e["sdn_type"] == "entity")
        vessels = sum(1 for e in entries if e["sdn_type"] == "vessel")
        aircraft = sum(1 for e in entries if e["sdn_type"] == "aircraft")

        high_risk_count = sum(
            1 for e in entries
            if any(p in e.get("program", "") for p in SDN_PROGRAMS_HIGH_RISK)
        )

        # Summary signal -- finint
        signals.append({
            "module": "finint",
            "category": "sanctions",
            "severity": 3,
            "location": "United States (OFAC)",
            "lat": 38.8977,
            "lon": -77.0365,
            "timestamp": now,
            "summary": (
                f"OFAC SDN list loaded: {len(entries)} designated entries "
                f"-- {individuals} individuals, {entities} entities, "
                f"{vessels} vessels, {aircraft} aircraft. "
                f"{high_risk_count} in high-risk programs "
                f"(SDGT, IRAN, DPRK, CYBER2, RUSSIA, CHINA-MIL)."
            ),
            "raw_data": {
                "total": len(entries),
                "individuals": individuals,
                "entities": entities,
                "vessels": vessels,
                "aircraft": aircraft,
                "high_risk_programs": high_risk_count,
                "source": "treasury.gov/ofac",
            },
            "entity_ids": [],
            "feed_source": "ofac_sdn",
        })

        # Summary signal -- supply_chain
        signals.append({
            "module": "supply_chain",
            "category": "sanctions_list",
            "severity": 2,
            "location": "Global",
            "lat": None,
            "lon": None,
            "timestamp": now,
            "summary": (
                f"OFAC SDN sanctions list initialized with {len(entries)} "
                f"entries for supply chain screening."
            ),
            "raw_data": {"total": len(entries), "source": "treasury.gov/ofac"},
            "entity_ids": [],
            "feed_source": "ofac_sdn",
        })

        # Top high-risk entries as individual signals (cap at 20)
        high_risk_entries = [
            e for e in entries
            if any(p in e.get("program", "") for p in SDN_PROGRAMS_HIGH_RISK)
        ][:20]

        for entry in high_risk_entries:
            signals.append(self._entry_to_signal(entry, now))

        return signals

    def _build_update_signals(
        self, entries: list[dict[str, Any]], now: datetime,
    ) -> list[dict[str, Any]]:
        """On subsequent runs (list changed), emit update summary + sample entries."""
        signals: list[dict[str, Any]] = []

        signals.append({
            "module": "finint",
            "category": "sanctions_update",
            "severity": 4,
            "location": "United States (OFAC)",
            "lat": 38.8977,
            "lon": -77.0365,
            "timestamp": now,
            "summary": (
                f"OFAC SDN list UPDATED -- {len(entries)} entries. "
                f"List has changed since last check. Review new designations."
            ),
            "raw_data": {"total": len(entries), "source": "treasury.gov/ofac"},
            "entity_ids": [],
            "feed_source": "ofac_sdn",
        })

        # Emit first 30 entries as individual signals
        for entry in entries[:30]:
            signals.append(self._entry_to_signal(entry, now))

        return signals

    def _entry_to_signal(self, entry: dict[str, Any], now: datetime) -> dict[str, Any]:
        """Convert a single SDN entry dict into a signal dict."""
        program = entry.get("program", "")
        sev = 4 if any(p in program for p in {"SDGT", "CYBER2", "DPRK"}) else 3

        title_part = f" {entry['title']}" if entry.get("title") else ""
        summary = (
            f"OFAC SDN: {entry['name']} [{entry['sdn_type']}] "
            f"-- Program: {program}.{title_part}"
        ).strip()

        raw = {k: v for k, v in entry.items() if k != "is_first_run"}

        return {
            "module": "finint",
            "category": "sanctioned_entity",
            "severity": sev,
            "location": _extract_location(entry),
            "lat": None,
            "lon": None,
            "timestamp": now,
            "summary": summary,
            "raw_data": raw,
            "entity_ids": [],
            "feed_source": "ofac_sdn",
        }


def _extract_location(entry: dict[str, Any]) -> str:
    """Try to extract a geographic location from program or vessel flag."""
    program = entry.get("program", "")
    for keyword, location in (
        ("IRAN", "Iran"),
        ("SYRIA", "Syria"),
        ("DPRK", "North Korea"),
        ("NORTH KOREA", "North Korea"),
        ("RUSSIA", "Russia"),
        ("CHINA", "China"),
        ("CUBA", "Cuba"),
        ("VENEZUELA", "Venezuela"),
        ("LIBYA", "Libya"),
        ("SOMALIA", "Somalia"),
        ("YEMEN", "Yemen"),
    ):
        if keyword in program:
            return location
    flag = entry.get("vessel_flag", "")
    if flag:
        return flag
    return "Unknown"
