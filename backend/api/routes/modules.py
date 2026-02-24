"""Module-specific API routes for all 13 intelligence modules."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import (
    CounterIntelAccessLog,
    CounterIntelPersonnel,
    CryptoAddress,
    DisinfoNarrative,
    FinintTransaction,
    GeospatialROI,
    MasintSignature,
    SigintIntercept,
    Signal,
    SocialNetworkNode,
    SupplyChainSupplier,
    WmdFacility,
    WmdIndicator,
    get_session,
)

router = APIRouter(prefix="/modules", tags=["modules"])


# ── Crisis ──────────────────────────────────

@router.get("/crisis/indicators")
async def crisis_indicators(
    hours: int = Query(24),
    db: AsyncSession = Depends(get_session),
):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = await db.execute(
        select(Signal)
        .where(Signal.module == "crisis", Signal.timestamp >= cutoff)
        .order_by(Signal.timestamp.desc())
    )
    signals = result.scalars().all()

    indicators = {
        "civil_unrest": {"score": 0, "categories": {"protest": 2.0, "violence": 3.0, "governance": 1.5}},
        "humanitarian_stress": {"score": 0, "categories": {"drought": 2.5, "health": 2.0, "displacement": 2.0}},
        "economic_shock": {"score": 0, "categories": {"inflation": 2.5, "currency": 2.0, "employment": 1.5}},
    }

    for sig in signals:
        for ind_name, ind in indicators.items():
            w = ind["categories"].get(sig.category, 0)
            if w:
                ind["score"] += sig.severity * w

    return {
        "indicators": {k: {"score": round(v["score"], 1), "categories": v["categories"]} for k, v in indicators.items()},
        "signal_count": len(signals),
        "time_window_hours": hours,
    }


# ── FININT ──────────────────────────────────

@router.get("/finint/transactions")
async def finint_transactions(
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(FinintTransaction).order_by(FinintTransaction.timestamp.desc()).limit(limit)
    )
    return [
        {
            "id": t.id, "tx_id": t.tx_id, "timestamp": str(t.timestamp),
            "amount": t.amount, "currency": t.currency,
            "sender": t.sender, "receiver": t.receiver,
            "sender_jurisdiction": t.sender_jurisdiction,
            "receiver_jurisdiction": t.receiver_jurisdiction,
            "description": t.description,
        }
        for t in result.scalars().all()
    ]


# ── Crypto ──────────────────────────────────

@router.get("/crypto/addresses")
async def crypto_addresses(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(CryptoAddress).order_by(CryptoAddress.risk_score.desc())
    )
    return [
        {
            "id": a.id, "address": a.address, "currency": a.currency,
            "risk_score": a.risk_score, "risk_tier": a.risk_tier,
            "tx_count": a.tx_count, "total_in": a.total_in, "total_out": a.total_out,
            "context": json.loads(a.context) if a.context else [],
        }
        for a in result.scalars().all()
    ]


# ── Disinfo ─────────────────────────────────

@router.get("/disinfo/narratives")
async def disinfo_narratives(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(DisinfoNarrative).order_by(DisinfoNarrative.created_at.desc())
    )
    return [
        {
            "id": n.id, "narrative_tag": n.narrative_tag, "primary_claim": n.primary_claim,
            "platforms": json.loads(n.platforms) if n.platforms else [],
            "first_seen": str(n.first_seen) if n.first_seen else None,
            "post_count": n.post_count, "engagement_total": n.engagement_total,
            "fact_check_verdict": n.fact_check_verdict,
        }
        for n in result.scalars().all()
    ]


# ── SIGINT ──────────────────────────────────

@router.get("/sigint/intercepts")
async def sigint_intercepts(
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(SigintIntercept).order_by(SigintIntercept.timestamp.desc()).limit(limit)
    )
    return [
        {
            "id": i.id, "timestamp": str(i.timestamp), "frequency_mhz": i.frequency_mhz,
            "modulation": i.modulation, "service": i.service,
            "classification": i.classification, "rssi_dbm": i.rssi_dbm, "notes": i.notes,
        }
        for i in result.scalars().all()
    ]


# ── MASINT ──────────────────────────────────

@router.get("/masint/signatures")
async def masint_signatures(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(MasintSignature).order_by(MasintSignature.created_at.desc())
    )
    return [
        {
            "id": s.id, "target_class": s.target_class,
            "features": json.loads(s.features) if s.features else {},
            "sample_rate": s.sample_rate, "duration": s.duration,
            "classification_confidence": s.classification_confidence,
        }
        for s in result.scalars().all()
    ]


# ── Supply Chain ────────────────────────────

@router.get("/supply-chain/risk")
async def supply_chain_risk(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(SupplyChainSupplier).order_by(SupplyChainSupplier.risk_score.desc())
    )
    return [
        {
            "id": s.id, "name": s.name, "country": s.country, "sector": s.sector,
            "risk_score": s.risk_score, "risk_tier": s.risk_tier,
            "concentration_share": s.concentration_share, "sanctions_flag": s.sanctions_flag,
        }
        for s in result.scalars().all()
    ]


# ── Social ──────────────────────────────────

@router.get("/social/graph")
async def social_graph(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(SocialNetworkNode).order_by(SocialNetworkNode.degree_centrality.desc())
    )
    return [
        {
            "id": n.id, "platform": n.platform, "account_name": n.account_name,
            "degree_centrality": n.degree_centrality,
            "betweenness_centrality": n.betweenness_centrality,
            "community_id": n.community_id,
        }
        for n in result.scalars().all()
    ]


# ── Actors ──────────────────────────────────

@router.get("/actors/network")
async def actors_network(
    db: AsyncSession = Depends(get_session),
):
    # Uses the entity/relationship system from the core entities routes
    return {"message": "Use /api/entities with module=actors for actor data"}


# ── ORBAT ───────────────────────────────────

@router.get("/orbat/assessments")
async def orbat_assessments():
    return {"message": "Create assessments via the ORBAT module interface"}


# ── Maritime ───────────────────────────────

@router.get("/maritime/vessels")
async def maritime_vessels(
    hours: int = Query(1),
    db: AsyncSession = Depends(get_session),
):
    """Get recent vessel position signals."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = await db.execute(
        select(Signal)
        .where(Signal.module == "maritime", Signal.timestamp >= cutoff)
        .order_by(Signal.timestamp.desc())
        .limit(200)
    )
    vessels = []
    seen_mmsi = set()
    for s in result.scalars().all():
        raw = json.loads(s.raw_data) if s.raw_data else {}
        mmsi = raw.get("mmsi", "")
        if mmsi and mmsi not in seen_mmsi:
            seen_mmsi.add(mmsi)
            vessels.append({
                "id": s.id,
                "mmsi": mmsi,
                "name": raw.get("name", raw.get("vessel_name", "Unknown")),
                "lat": s.lat,
                "lon": s.lon,
                "speed": raw.get("speed_kts", raw.get("speed", 0)),
                "course": raw.get("course_deg", raw.get("course", 0)),
                "heading": raw.get("heading_deg", raw.get("heading", 0)),
                "ship_type": raw.get("ship_type", "Unknown"),
                "destination": raw.get("destination", ""),
                "flag": raw.get("flag_country", raw.get("flag", "")),
                "timestamp": str(s.timestamp),
            })
    return vessels


# ── Geospatial ──────────────────────────────

@router.get("/geospatial/rois")
async def geospatial_rois(
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(GeospatialROI).order_by(GeospatialROI.created_at.desc())
    )
    return [
        {
            "id": r.id, "name": r.name,
            "bbox": json.loads(r.bbox) if r.bbox else {},
            "crs": r.crs, "analysis_method": r.analysis_method,
            "threshold": r.threshold, "change_detected": r.change_detected,
            "change_area_km2": r.change_area_km2,
            "last_checked": str(r.last_checked) if r.last_checked else None,
            "alert_enabled": r.alert_enabled,
        }
        for r in result.scalars().all()
    ]


# ── WMD / CBRNE ──────────────────────────────

@router.get("/wmd/facilities")
async def wmd_facilities(
    db: AsyncSession = Depends(get_session),
):
    """Get all monitored WMD/CBRNE facilities."""
    result = await db.execute(
        select(WmdFacility).order_by(WmdFacility.risk_score.desc())
    )
    return [
        {
            "id": f.id, "name": f.name, "facility_type": f.facility_type,
            "country": f.country, "lat": f.lat, "lon": f.lon,
            "status": f.status, "risk_score": f.risk_score,
            "threat_level": f.threat_level,
            "last_activity": str(f.last_activity) if f.last_activity else None,
            "monitoring_priority": f.monitoring_priority, "notes": f.notes,
        }
        for f in result.scalars().all()
    ]


@router.get("/wmd/indicators")
async def wmd_indicators(
    facility_id: int | None = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """Get proliferation I&W indicators."""
    stmt = select(WmdIndicator).order_by(WmdIndicator.detected_at.desc())
    if facility_id is not None:
        stmt = stmt.where(WmdIndicator.facility_id == facility_id)
    result = await db.execute(stmt.limit(200))
    return [
        {
            "id": ind.id, "facility_id": ind.facility_id,
            "indicator_type": ind.indicator_type,
            "facility_type": ind.facility_type,
            "description": ind.description,
            "confidence": ind.confidence, "severity": ind.severity,
            "country": ind.country, "status": ind.status,
            "detected_at": str(ind.detected_at),
        }
        for ind in result.scalars().all()
    ]


# ── Counterintelligence ──────────────────────

@router.get("/counterintel/personnel")
async def counterintel_personnel(
    db: AsyncSession = Depends(get_session),
):
    """Get personnel with insider threat risk scores."""
    result = await db.execute(
        select(CounterIntelPersonnel).order_by(CounterIntelPersonnel.risk_score.desc())
    )
    return [
        {
            "id": p.id, "user_id": p.user_id, "name": p.name,
            "department": p.department, "clearance": p.clearance,
            "risk_score": p.risk_score, "alert_count": p.alert_count,
            "last_activity": str(p.last_activity) if p.last_activity else None,
        }
        for p in result.scalars().all()
    ]


@router.get("/counterintel/access-logs")
async def counterintel_access_logs(
    user_id: str = Query(""),
    flagged_only: bool = Query(False),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_session),
):
    """Get access logs, optionally filtered by user or flagged status."""
    stmt = select(CounterIntelAccessLog).order_by(CounterIntelAccessLog.timestamp.desc())
    if user_id:
        stmt = stmt.where(CounterIntelAccessLog.user_id == user_id)
    if flagged_only:
        stmt = stmt.where(CounterIntelAccessLog.flagged == True)
    result = await db.execute(stmt.limit(limit))
    return [
        {
            "id": log.id, "user_id": log.user_id, "event_type": log.event_type,
            "status": log.status, "asset_id": log.asset_id,
            "asset_path": log.asset_path, "bytes_out": log.bytes_out,
            "flagged": log.flagged, "timestamp": str(log.timestamp),
        }
        for log in result.scalars().all()
    ]
