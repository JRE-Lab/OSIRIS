from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import Alert, Entity, Signal, get_session
from backend.core.schemas import AlertResponse, DashboardStats
from backend.feeds.manager import feed_manager

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardStats)
async def get_dashboard(db: AsyncSession = Depends(get_session)):
    # Total counts
    total_entities = (await db.execute(select(func.count(Entity.id)))).scalar() or 0
    total_signals = (await db.execute(select(func.count(Signal.id)))).scalar() or 0
    total_alerts = (await db.execute(
        select(func.count(Alert.id)).where(Alert.status == "new")
    )).scalar() or 0

    # Alerts by tier
    result = await db.execute(
        select(Alert.risk_tier, func.count(Alert.id))
        .where(Alert.status == "new")
        .group_by(Alert.risk_tier)
    )
    alerts_by_tier = {row[0]: row[1] for row in result.all()}

    # Signals by module (last 24h)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    result = await db.execute(
        select(Signal.module, func.count(Signal.id))
        .where(Signal.timestamp >= cutoff)
        .group_by(Signal.module)
    )
    signals_by_module = {row[0]: row[1] for row in result.all()}

    # Recent alerts (top 10)
    result = await db.execute(
        select(Alert)
        .where(Alert.status == "new")
        .order_by(Alert.risk_score.desc())
        .limit(10)
    )
    recent_alerts = []
    for a in result.scalars().all():
        recent_alerts.append(AlertResponse(
            id=a.id,
            module=a.module,
            alert_type=a.alert_type,
            risk_score=a.risk_score,
            risk_tier=a.risk_tier,
            description=a.description,
            entity_ids=json.loads(a.entity_ids) if a.entity_ids else [],
            signal_ids=json.loads(a.signal_ids) if a.signal_ids else [],
            status=a.status,
            created_at=a.created_at,
        ))

    # Composite threat level (weighted by alert tiers)
    tier_weights = {"low": 10, "medium": 30, "high": 60, "critical": 100}
    if total_alerts > 0:
        weighted_sum = sum(alerts_by_tier.get(t, 0) * w for t, w in tier_weights.items())
        threat_level = min(100, weighted_sum / max(total_alerts, 1))
    else:
        threat_level = 0.0

    return DashboardStats(
        total_entities=total_entities,
        total_signals=total_signals,
        total_alerts=total_alerts,
        alerts_by_tier=alerts_by_tier,
        signals_by_module=signals_by_module,
        recent_alerts=recent_alerts,
        feed_status={name: s.status for name, s in feed_manager.get_all_status().items()},
        threat_level=threat_level,
    )
