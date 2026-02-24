from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import Signal, get_session
from backend.core.schemas import SignalCreate, SignalResponse

router = APIRouter(prefix="/signals", tags=["signals"])


def _signal_to_response(s: Signal) -> SignalResponse:
    return SignalResponse(
        id=s.id,
        module=s.module,
        category=s.category,
        severity=s.severity,
        location=s.location,
        lat=s.lat,
        lon=s.lon,
        timestamp=s.timestamp,
        summary=s.summary,
        raw_data=json.loads(s.raw_data) if s.raw_data else {},
        entity_ids=json.loads(s.entity_ids) if s.entity_ids else [],
        feed_source=s.feed_source,
        created_at=s.created_at,
    )


@router.get("", response_model=list[SignalResponse])
async def list_signals(
    module: str = Query("", description="Filter by module"),
    category: str = Query("", description="Filter by category"),
    min_severity: int = Query(1, ge=1, le=5),
    hours: int = Query(24, description="Time window in hours"),
    has_location: str = Query("", description="Filter to signals with lat/lon"),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_session),
):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if module:
        stmt = stmt.where(Signal.module == module)
    if category:
        stmt = stmt.where(Signal.category == category)
    if min_severity > 1:
        stmt = stmt.where(Signal.severity >= min_severity)
    if has_location.lower() in ("true", "1", "yes"):
        stmt = stmt.where(Signal.lat.isnot(None), Signal.lon.isnot(None))

    stmt = stmt.order_by(Signal.timestamp.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return [_signal_to_response(s) for s in result.scalars().all()]


@router.post("", response_model=SignalResponse)
async def create_signal(
    body: SignalCreate,
    db: AsyncSession = Depends(get_session),
):
    signal = Signal(
        module=body.module,
        category=body.category,
        severity=body.severity,
        location=body.location,
        lat=body.lat,
        lon=body.lon,
        timestamp=body.timestamp,
        summary=body.summary,
        raw_data=json.dumps(body.raw_data),
        entity_ids=json.dumps(body.entity_ids),
        feed_source=body.feed_source,
    )
    db.add(signal)
    await db.commit()
    await db.refresh(signal)
    return _signal_to_response(signal)


@router.get("/stats")
async def signal_stats(
    hours: int = Query(24),
    db: AsyncSession = Depends(get_session),
):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = await db.execute(
        select(Signal.module, func.count(Signal.id))
        .where(Signal.timestamp >= cutoff)
        .group_by(Signal.module)
    )
    by_module = {row[0]: row[1] for row in result.all()}

    result = await db.execute(
        select(Signal.severity, func.count(Signal.id))
        .where(Signal.timestamp >= cutoff)
        .group_by(Signal.severity)
    )
    by_severity = {str(row[0]): row[1] for row in result.all()}

    return {"by_module": by_module, "by_severity": by_severity}
