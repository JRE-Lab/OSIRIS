"""Seed sample data for WMD/CBRNE and Counterintelligence modules.

Run: python -m backend.seed_data
"""

from __future__ import annotations

import asyncio
import json
import random
from datetime import datetime, timedelta, timezone

from backend.core.database import (
    CounterIntelAccessLog,
    CounterIntelPersonnel,
    Signal,
    WmdFacility,
    WmdIndicator,
    async_session,
    init_db,
)


def _utcnow():
    return datetime.now(timezone.utc)


def _past(hours: int):
    return _utcnow() - timedelta(hours=hours)


# ── WMD Facilities ─────────────────────────────

WMD_FACILITIES = [
    {"name": "Natanz Fuel Enrichment Plant", "facility_type": "nuclear", "country": "Iran", "lat": 33.72, "lon": 51.73, "status": "active", "risk_score": 82.0, "threat_level": "high", "monitoring_priority": 1, "notes": "Underground enrichment halls, advanced IR-6 centrifuges"},
    {"name": "Yongbyon Nuclear Complex", "facility_type": "nuclear", "country": "North Korea", "lat": 39.80, "lon": 125.75, "status": "active", "risk_score": 91.0, "threat_level": "imminent", "monitoring_priority": 1, "notes": "5MWe reactor, reprocessing facility, uranium enrichment"},
    {"name": "Parchin Military Complex", "facility_type": "nuclear", "country": "Iran", "lat": 35.52, "lon": 51.77, "status": "suspected", "risk_score": 65.0, "threat_level": "elevated", "monitoring_priority": 2, "notes": "Suspected explosive testing for nuclear weapons design"},
    {"name": "Al-Muthanna State Establishment", "facility_type": "chemical", "country": "Iraq", "lat": 32.38, "lon": 44.36, "status": "dismantled", "risk_score": 15.0, "threat_level": "routine", "monitoring_priority": 4, "notes": "Former CW production site, OPCW verified destruction"},
    {"name": "Sanumdong Missile R&D", "facility_type": "missile", "country": "North Korea", "lat": 39.04, "lon": 125.74, "status": "active", "risk_score": 88.0, "threat_level": "high", "monitoring_priority": 1, "notes": "ICBM assembly and testing facility"},
    {"name": "Khushab Nuclear Complex", "facility_type": "nuclear", "country": "Pakistan", "lat": 32.02, "lon": 72.18, "status": "active", "risk_score": 58.0, "threat_level": "elevated", "monitoring_priority": 2, "notes": "4 plutonium production reactors"},
    {"name": "Wuhan Institute of Virology", "facility_type": "biological", "country": "China", "lat": 30.37, "lon": 114.35, "status": "active", "risk_score": 42.0, "threat_level": "elevated", "monitoring_priority": 3, "notes": "BSL-4 lab, coronavirus research programs"},
    {"name": "Shahid Hemmat Industrial Group", "facility_type": "missile", "country": "Iran", "lat": 35.69, "lon": 51.42, "status": "active", "risk_score": 72.0, "threat_level": "high", "monitoring_priority": 2, "notes": "Liquid-fueled ballistic missile development"},
]

WMD_INDICATORS = [
    {"facility_type": "nuclear", "indicator_type": "procurement", "description": "Bulk purchase of maraging steel (350-grade) by front company linked to enrichment program", "confidence": 0.75, "severity": 4, "country": "Iran", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "construction", "description": "Satellite imagery shows new tunnel entrance at enrichment facility, concrete trucks observed", "confidence": 0.85, "severity": 4, "country": "North Korea", "status": "confirmed"},
    {"facility_type": "nuclear", "indicator_type": "emissions", "description": "Krypton-85 detected at levels consistent with spent fuel reprocessing activity", "confidence": 0.90, "severity": 5, "country": "North Korea", "status": "confirmed"},
    {"facility_type": "missile", "indicator_type": "testing", "description": "Seismic signatures consistent with solid rocket motor static test, Richter 2.1", "confidence": 0.80, "severity": 4, "country": "North Korea", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "personnel", "description": "Senior nuclear physicist from established weapons program relocated to new facility", "confidence": 0.60, "severity": 3, "country": "Iran", "status": "new"},
    {"facility_type": "chemical", "indicator_type": "procurement", "description": "Large order of phosphorus trichloride from European chemical supplier, end-use unclear", "confidence": 0.55, "severity": 3, "country": "Syria", "status": "new"},
    {"facility_type": "missile", "indicator_type": "transport", "description": "TEL (Transporter Erector Launcher) convoy spotted moving toward known launch site", "confidence": 0.70, "severity": 5, "country": "North Korea", "status": "confirmed"},
    {"facility_type": "biological", "indicator_type": "construction", "description": "Expansion of BSL-3 containment wing with dual-use fermentation equipment", "confidence": 0.50, "severity": 3, "country": "China", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "financial", "description": "Shell company network moving $12M through UAE banks, linked to centrifuge components", "confidence": 0.65, "severity": 4, "country": "Iran", "status": "new"},
    {"facility_type": "dual_use", "indicator_type": "procurement", "description": "Carbon fiber composite shipment diverted from industrial to military end-user", "confidence": 0.70, "severity": 3, "country": "Pakistan", "status": "new"},
]

WMD_SIGNALS = [
    {"category": "proliferation_intel", "severity": 4, "location": "Iran", "summary": "IAEA reports Iran enriching uranium to 60%, exceeding JCPOA limits by significant margin"},
    {"category": "proliferation_intel", "severity": 5, "location": "North Korea", "summary": "North Korea conducts new ballistic missile test over Sea of Japan, range exceeds 5,000km"},
    {"category": "dual_use_trade", "severity": 3, "location": "Pakistan", "summary": "Customs intercept of ring magnets and flow-forming machines at Dubai port, Pakistan-bound"},
    {"category": "proliferation_intel", "severity": 3, "location": "Syria", "summary": "OPCW team denied access to suspected chemical storage facility in northern Syria"},
    {"category": "proliferation_intel", "severity": 4, "location": "North Korea", "summary": "Satellite imagery shows steam venting from Yongbyon reactor, consistent with restart"},
    {"category": "dual_use_trade", "severity": 3, "location": "Iran", "summary": "European export control alert: vacuum pump order matches centrifuge cascade specifications"},
    {"category": "proliferation_intel", "severity": 2, "location": "China", "summary": "Published research paper describes gain-of-function experiments on novel pathogen strains"},
]

# ── Counterintel Personnel & Logs ─────────────

CI_PERSONNEL = [
    {"user_id": "u001", "name": "James Morrison", "department": "Operations", "clearance": "Top Secret", "risk_score": 12.0, "alert_count": 0},
    {"user_id": "u002", "name": "Sarah Chen", "department": "Intelligence Analysis", "clearance": "Top Secret", "risk_score": 8.0, "alert_count": 0},
    {"user_id": "u003", "name": "Michael Rodriguez", "department": "IT Security", "clearance": "Secret", "risk_score": 25.0, "alert_count": 1},
    {"user_id": "u004", "name": "Elena Volkov", "department": "Research", "clearance": "Secret", "risk_score": 78.0, "alert_count": 6},
    {"user_id": "u005", "name": "David Kim", "department": "Communications", "clearance": "Confidential", "risk_score": 15.0, "alert_count": 0},
    {"user_id": "u006", "name": "Rachel Thompson", "department": "Human Resources", "clearance": "Confidential", "risk_score": 5.0, "alert_count": 0},
    {"user_id": "u007", "name": "Dmitri Petrov", "department": "Operations", "clearance": "Top Secret", "risk_score": 85.0, "alert_count": 9},
    {"user_id": "u008", "name": "Lisa Patel", "department": "Finance", "clearance": "Secret", "risk_score": 32.0, "alert_count": 2},
]

# Generate access log events
def _generate_ci_logs() -> list[dict]:
    logs = []
    assets = [
        ("a001", "/classified/ops/mission-reports/", "Top Secret"),
        ("a002", "/classified/intel/source-registry/", "Top Secret"),
        ("a003", "/classified/comms/intercepts/", "Secret"),
        ("a004", "/restricted/hr/personnel-files/", "Confidential"),
        ("a005", "/classified/research/biodefense/", "Secret"),
        ("a006", "/classified/ops/agent-covers/", "Top Secret"),
    ]

    for day_offset in range(7):
        for user in CI_PERSONNEL:
            uid = user["user_id"]
            base_time = _past(24 * (7 - day_offset))

            # Normal activity: 5-15 events per day
            n_events = random.randint(5, 15)
            for _ in range(n_events):
                hour = random.randint(8, 17)
                minute = random.randint(0, 59)
                ts = base_time.replace(hour=hour, minute=minute)
                asset = random.choice(assets)
                logs.append({
                    "user_id": uid,
                    "event_type": "file_access",
                    "status": "success",
                    "asset_id": asset[0],
                    "asset_path": asset[1],
                    "bytes_out": 0,
                    "flagged": False,
                    "timestamp": ts,
                })

            # Login events
            login_hour = random.randint(7, 9)
            logs.append({
                "user_id": uid,
                "event_type": "login",
                "status": "success",
                "asset_id": "",
                "asset_path": "",
                "bytes_out": 0,
                "flagged": False,
                "timestamp": base_time.replace(hour=login_hour, minute=random.randint(0, 30)),
            })

    # Anomalous activity for u004 (Elena Volkov) — insider threat indicators
    for day_offset in range(3):
        base = _past(24 * (3 - day_offset))

        # Off-hours login
        logs.append({
            "user_id": "u004", "event_type": "login", "status": "success",
            "asset_id": "", "asset_path": "", "bytes_out": 0, "flagged": True,
            "timestamp": base.replace(hour=23, minute=15),
        })

        # High-volume file access (30+ files)
        for i in range(35):
            asset = random.choice(assets)
            logs.append({
                "user_id": "u004", "event_type": "file_access", "status": "success",
                "asset_id": asset[0], "asset_path": asset[1], "bytes_out": 0, "flagged": True,
                "timestamp": base.replace(hour=23, minute=20 + (i % 40)),
            })

        # Large data transfer
        logs.append({
            "user_id": "u004", "event_type": "file_access", "status": "success",
            "asset_id": "a002", "asset_path": "/classified/intel/source-registry/",
            "bytes_out": 75_000_000, "flagged": True,
            "timestamp": base.replace(hour=23, minute=55),
        })

    # Anomalous activity for u007 (Dmitri Petrov) — failed logins + clearance violations
    for day_offset in range(5):
        base = _past(24 * (5 - day_offset))

        # 6 failed logins in 30 min
        for i in range(6):
            logs.append({
                "user_id": "u007", "event_type": "login", "status": "failed",
                "asset_id": "", "asset_path": "", "bytes_out": 0, "flagged": True,
                "timestamp": base.replace(hour=14, minute=i * 5),
            })

        # USB insert + file access
        logs.append({
            "user_id": "u007", "event_type": "usb_insert", "status": "success",
            "asset_id": "", "asset_path": "", "bytes_out": 0, "flagged": True,
            "timestamp": base.replace(hour=15, minute=0),
        })
        logs.append({
            "user_id": "u007", "event_type": "file_access", "status": "success",
            "asset_id": "a006", "asset_path": "/classified/ops/agent-covers/",
            "bytes_out": 120_000_000, "flagged": True,
            "timestamp": base.replace(hour=15, minute=5),
        })

    # u008 (Lisa Patel) — moderate risk: occasional off-hours
    logs.append({
        "user_id": "u008", "event_type": "login", "status": "success",
        "asset_id": "", "asset_path": "", "bytes_out": 0, "flagged": True,
        "timestamp": _past(48).replace(hour=22, minute=30),
    })
    logs.append({
        "user_id": "u008", "event_type": "login", "status": "success",
        "asset_id": "", "asset_path": "", "bytes_out": 0, "flagged": True,
        "timestamp": _past(24).replace(hour=3, minute=15),
    })

    return logs


async def seed():
    """Insert sample data into the database."""
    await init_db()

    async with async_session() as db:
        # ── WMD Facilities ──
        facility_ids = []
        for f in WMD_FACILITIES:
            fac = WmdFacility(
                name=f["name"], facility_type=f["facility_type"], country=f["country"],
                lat=f["lat"], lon=f["lon"], status=f["status"],
                risk_score=f["risk_score"], threat_level=f["threat_level"],
                last_activity=_past(random.randint(1, 72)),
                monitoring_priority=f["monitoring_priority"], notes=f["notes"],
            )
            db.add(fac)
            await db.flush()
            facility_ids.append(fac.id)

        # ── WMD Indicators (link to random facility) ──
        for ind in WMD_INDICATORS:
            # Link to a facility of matching type if possible
            matching = [fid for fid, f in zip(facility_ids, WMD_FACILITIES) if f["facility_type"] == ind["facility_type"]]
            fid = random.choice(matching) if matching else random.choice(facility_ids)
            db.add(WmdIndicator(
                facility_id=fid,
                indicator_type=ind["indicator_type"], facility_type=ind["facility_type"],
                description=ind["description"], confidence=ind["confidence"],
                severity=ind["severity"], country=ind["country"], status=ind["status"],
                detected_at=_past(random.randint(1, 168)),
            ))

        # ── WMD Signals ──
        for sig in WMD_SIGNALS:
            db.add(Signal(
                module="wmd", category=sig["category"], severity=sig["severity"],
                location=sig["location"], timestamp=_past(random.randint(1, 72)),
                summary=sig["summary"], raw_data=json.dumps({"source": "seed_data"}),
                entity_ids="[]", feed_source="seed",
            ))

        # ── Counterintel Personnel ──
        for p in CI_PERSONNEL:
            db.add(CounterIntelPersonnel(
                user_id=p["user_id"], name=p["name"], department=p["department"],
                clearance=p["clearance"], risk_score=p["risk_score"],
                alert_count=p["alert_count"],
                last_activity=_past(random.randint(1, 24)),
            ))

        # ── Counterintel Access Logs ──
        ci_logs = _generate_ci_logs()
        for log in ci_logs:
            db.add(CounterIntelAccessLog(
                user_id=log["user_id"], event_type=log["event_type"],
                status=log["status"], asset_id=log["asset_id"],
                asset_path=log["asset_path"], bytes_out=log["bytes_out"],
                flagged=log["flagged"], timestamp=log["timestamp"],
            ))

        await db.commit()

    print(f"Seeded: {len(WMD_FACILITIES)} facilities, {len(WMD_INDICATORS)} indicators, "
          f"{len(WMD_SIGNALS)} WMD signals, {len(CI_PERSONNEL)} personnel, {len(ci_logs)} access logs")


if __name__ == "__main__":
    asyncio.run(seed())
