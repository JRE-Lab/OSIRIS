"""Seed made-up sample data for the WMD/CBRNE and Counterintelligence pages.

Sites, countries, people, scores and events are fictional.

Run: python -m backend.seed_data
"""

from __future__ import annotations

import asyncio
import json
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from backend.core.database import (
    Alert,
    CounterIntelAccessLog,
    CounterIntelPersonnel,
    Signal,
    WmdFacility,
    WmdIndicator,
    async_session,
    init_db,
)
from backend.modules.counterintel.detection import (
    CLEARANCE_RANK,
    ClearanceLevel,
    compute_user_risk_score,
    detect_anomalies,
)


def _utcnow():
    return datetime.now(timezone.utc)


def _past(hours: int):
    return _utcnow() - timedelta(hours=hours)


# ── WMD Facilities ─────────────────────────────

WMD_FACILITIES = [
    {"name": "Sample Site A", "facility_type": "nuclear", "country": "Country A", "lat": -20.0, "lon": -20.0, "status": "active", "risk_score": 82.0, "threat_level": "high", "monitoring_priority": 1, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site B", "facility_type": "nuclear", "country": "Country B", "lat": -23.0, "lon": -22.0, "status": "active", "risk_score": 91.0, "threat_level": "imminent", "monitoring_priority": 1, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site C", "facility_type": "nuclear", "country": "Country A", "lat": -26.0, "lon": -24.0, "status": "suspected", "risk_score": 65.0, "threat_level": "elevated", "monitoring_priority": 2, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site D", "facility_type": "chemical", "country": "Country F", "lat": -29.0, "lon": -26.0, "status": "dismantled", "risk_score": 15.0, "threat_level": "routine", "monitoring_priority": 4, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site E", "facility_type": "missile", "country": "Country B", "lat": -32.0, "lon": -28.0, "status": "active", "risk_score": 88.0, "threat_level": "high", "monitoring_priority": 1, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site F", "facility_type": "nuclear", "country": "Country C", "lat": -35.0, "lon": -30.0, "status": "active", "risk_score": 58.0, "threat_level": "elevated", "monitoring_priority": 2, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site G", "facility_type": "biological", "country": "Country E", "lat": -38.0, "lon": -32.0, "status": "active", "risk_score": 42.0, "threat_level": "elevated", "monitoring_priority": 3, "notes": "Fictional site for demonstration"},
    {"name": "Sample Site H", "facility_type": "missile", "country": "Country A", "lat": -41.0, "lon": -34.0, "status": "active", "risk_score": 72.0, "threat_level": "high", "monitoring_priority": 2, "notes": "Fictional site for demonstration"},
]

WMD_INDICATORS = [
    {"facility_type": "nuclear", "indicator_type": "procurement", "description": "[SAMPLE] Bulk purchase of maraging steel (350-grade) by front company linked to enrichment program", "confidence": 0.75, "severity": 4, "country": "Country A", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "construction", "description": "[SAMPLE] Satellite imagery shows new tunnel entrance at enrichment facility, concrete trucks observed", "confidence": 0.85, "severity": 4, "country": "Country B", "status": "confirmed"},
    {"facility_type": "nuclear", "indicator_type": "emissions", "description": "[SAMPLE] Krypton-85 detected at levels consistent with spent fuel reprocessing activity", "confidence": 0.90, "severity": 5, "country": "Country B", "status": "confirmed"},
    {"facility_type": "missile", "indicator_type": "testing", "description": "[SAMPLE] Seismic signatures consistent with solid rocket motor static test, Richter 2.1", "confidence": 0.80, "severity": 4, "country": "Country B", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "personnel", "description": "[SAMPLE] Senior nuclear physicist from established weapons program relocated to new facility", "confidence": 0.60, "severity": 3, "country": "Country A", "status": "new"},
    {"facility_type": "chemical", "indicator_type": "procurement", "description": "[SAMPLE] Large order of phosphorus trichloride from chemical supplier, end-use unclear", "confidence": 0.55, "severity": 3, "country": "Country D", "status": "new"},
    {"facility_type": "missile", "indicator_type": "transport", "description": "[SAMPLE] TEL (Transporter Erector Launcher) convoy spotted moving toward known launch site", "confidence": 0.70, "severity": 5, "country": "Country B", "status": "confirmed"},
    {"facility_type": "biological", "indicator_type": "construction", "description": "[SAMPLE] Expansion of BSL-3 containment wing with dual-use fermentation equipment", "confidence": 0.50, "severity": 3, "country": "Country E", "status": "new"},
    {"facility_type": "nuclear", "indicator_type": "financial", "description": "[SAMPLE] Shell company network moving $12M through several banks, linked to centrifuge components", "confidence": 0.65, "severity": 4, "country": "Country A", "status": "new"},
    {"facility_type": "dual_use", "indicator_type": "procurement", "description": "[SAMPLE] Carbon fiber composite shipment diverted from industrial to military end-user", "confidence": 0.70, "severity": 3, "country": "Country C", "status": "new"},
]

WMD_SIGNALS = [
    {"category": "proliferation_intel", "severity": 4, "location": "Country A", "summary": "[SAMPLE] Inspectors report enrichment above the agreed limit"},
    {"category": "proliferation_intel", "severity": 5, "location": "Country B", "summary": "[SAMPLE] Long-range missile test reported at sea"},
    {"category": "dual_use_trade", "severity": 3, "location": "Country C", "summary": "[SAMPLE] Customs stop a shipment of dual-use machine parts"},
    {"category": "proliferation_intel", "severity": 3, "location": "Country D", "summary": "[SAMPLE] Inspectors refused access to a storage site"},
    {"category": "proliferation_intel", "severity": 4, "location": "Country B", "summary": "[SAMPLE] Imagery shows steam venting from a reactor"},
    {"category": "dual_use_trade", "severity": 3, "location": "Country A", "summary": "[SAMPLE] Export alert: pump order matches a dual-use specification"},
    {"category": "proliferation_intel", "severity": 2, "location": "Country E", "summary": "[SAMPLE] Published paper describes restricted biological research"},
]

# ── Counterintel Personnel & Logs ─────────────

CI_PERSONNEL = [
    {"user_id": "u001", "name": "Sample User 1", "department": "Operations", "clearance": "Top Secret"},
    {"user_id": "u002", "name": "Sample User 2", "department": "Intelligence Analysis", "clearance": "Top Secret"},
    {"user_id": "u003", "name": "Sample User 3", "department": "IT Security", "clearance": "Secret"},
    {"user_id": "u004", "name": "Sample User 4", "department": "Research", "clearance": "Secret"},
    {"user_id": "u005", "name": "Sample User 5", "department": "Communications", "clearance": "Confidential"},
    {"user_id": "u006", "name": "Sample User 6", "department": "Human Resources", "clearance": "Confidential"},
    {"user_id": "u007", "name": "Sample User 7", "department": "Operations", "clearance": "Top Secret"},
    {"user_id": "u008", "name": "Sample User 8", "department": "Finance", "clearance": "Secret"},
]

CI_ASSETS = [
    ("a001", "/classified/ops/mission-reports/", "Top Secret"),
    ("a002", "/classified/intel/source-registry/", "Top Secret"),
    ("a003", "/classified/comms/intercepts/", "Secret"),
    ("a004", "/restricted/hr/personnel-files/", "Confidential"),
    ("a005", "/classified/research/biodefense/", "Secret"),
    ("a006", "/classified/ops/agent-covers/", "Top Secret"),
]


def _rank(level: str) -> int:
    return CLEARANCE_RANK[ClearanceLevel(level)]


def _cleared_assets(user: dict) -> list[tuple[str, str, str]]:
    return [a for a in CI_ASSETS if _rank(a[2]) <= _rank(user["clearance"])]


# Generate access log events
def _generate_ci_logs() -> list[dict]:
    logs = []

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
                asset = random.choice(_cleared_assets(user))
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

    # Unusual activity for u004: insider threat indicators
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
            asset = random.choice(CI_ASSETS)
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

    # Unusual activity for u007: failed logins + clearance violations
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

    # u008: moderate risk: occasional off-hours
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


def analyse_ci_logs(logs: list[dict]) -> tuple[list[dict], dict[str, float]]:
    """Run the insider threat rules on the logs.

    Returns one alert per person and rule, and a risk score per person.
    """
    events = [{**log, "timestamp": log["timestamp"].isoformat()} for log in sorted(logs, key=lambda x: x["timestamp"])]
    hits = detect_anomalies(
        events,
        personnel={p["user_id"]: p for p in CI_PERSONNEL},
        assets={a: {"path": path, "required_clearance": level} for a, path, level in CI_ASSETS},
        approvals={p["user_id"]: {a[0] for a in _cleared_assets(p)} for p in CI_PERSONNEL},
    )
    grouped: dict[tuple[str, str], list] = {}
    for hit in hits:
        grouped.setdefault((hit.user_id, hit.alert_type.value), []).append(hit)
    alerts = [
        {"user_id": user, "alert_type": kind, "risk_score": group[0].risk_score,
         "description": f"[SAMPLE] {user}: {kind.replace('_', ' ')}, {len(group)} events. Latest: {group[-1].details}"}
        for (user, kind), group in grouped.items()
    ]
    scores = {p["user_id"]: compute_user_risk_score(hits, p["user_id"]) for p in CI_PERSONNEL}
    return alerts, scores


def _tier(score: float) -> str:
    return "critical" if score >= 85 else "high" if score >= 65 else "medium" if score >= 40 else "low"


async def seed():
    """Insert sample data into the database. Does nothing if it is already there."""
    await init_db()

    async with async_session() as db:
        if (await db.execute(select(CounterIntelPersonnel.id).limit(1))).first():
            print("Sample data is already loaded. Delete data/osiris.db to start again.")
            return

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

        # ── Counterintel: alerts and scores come from the detection rules ──
        ci_logs = _generate_ci_logs()
        ci_alerts, ci_scores = analyse_ci_logs(ci_logs)
        for a in ci_alerts:
            db.add(Alert(
                module="counterintel", alert_type=a["alert_type"], risk_score=a["risk_score"],
                risk_tier=_tier(a["risk_score"]), description=a["description"],
            ))

        for p in CI_PERSONNEL:
            db.add(CounterIntelPersonnel(
                user_id=p["user_id"], name=p["name"], department=p["department"],
                clearance=p["clearance"], risk_score=ci_scores[p["user_id"]],
                alert_count=sum(a["user_id"] == p["user_id"] for a in ci_alerts),
                last_activity=_past(random.randint(1, 24)),
            ))

        # ── Counterintel Access Logs ──
        for log in ci_logs:
            db.add(CounterIntelAccessLog(
                user_id=log["user_id"], event_type=log["event_type"],
                status=log["status"], asset_id=log["asset_id"],
                asset_path=log["asset_path"], bytes_out=log["bytes_out"],
                flagged=log["flagged"], timestamp=log["timestamp"],
            ))

        await db.commit()

    print(f"Seeded: {len(WMD_FACILITIES)} facilities, {len(WMD_INDICATORS)} indicators, "
          f"{len(WMD_SIGNALS)} WMD signals, {len(CI_PERSONNEL)} personnel, {len(ci_logs)} access logs, {len(ci_alerts)} alerts")


if __name__ == "__main__":
    asyncio.run(seed())
