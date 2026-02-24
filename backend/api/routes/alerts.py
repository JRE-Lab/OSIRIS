from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import Alert, get_session
from backend.core.schemas import AlertCreate, AlertResponse, AlertStatusUpdate

router = APIRouter(prefix="/alerts", tags=["alerts"])


def _alert_to_response(a: Alert) -> AlertResponse:
    return AlertResponse(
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
    )


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    module: str = Query(""),
    status: str = Query(""),
    risk_tier: str = Query(""),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_session),
):
    stmt = select(Alert)
    if module:
        stmt = stmt.where(Alert.module == module)
    if status:
        stmt = stmt.where(Alert.status == status)
    if risk_tier:
        stmt = stmt.where(Alert.risk_tier == risk_tier)
    stmt = stmt.order_by(Alert.risk_score.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return [_alert_to_response(a) for a in result.scalars().all()]


@router.post("", response_model=AlertResponse)
async def create_alert(
    body: AlertCreate,
    db: AsyncSession = Depends(get_session),
):
    alert = Alert(
        module=body.module,
        alert_type=body.alert_type,
        risk_score=body.risk_score,
        risk_tier=body.risk_tier,
        description=body.description,
        entity_ids=json.dumps(body.entity_ids),
        signal_ids=json.dumps(body.signal_ids),
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return _alert_to_response(alert)


@router.patch("/{alert_id}/status", response_model=AlertResponse)
async def update_alert_status(
    alert_id: int,
    body: AlertStatusUpdate,
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if body.status not in ("new", "reviewed", "dismissed"):
        raise HTTPException(status_code=400, detail="Invalid status")

    alert.status = body.status
    await db.commit()
    await db.refresh(alert)
    return _alert_to_response(alert)


@router.get("/stats")
async def alert_stats(db: AsyncSession = Depends(get_session)):
    result = await db.execute(
        select(Alert.risk_tier, func.count(Alert.id))
        .where(Alert.status == "new")
        .group_by(Alert.risk_tier)
    )
    by_tier = {row[0]: row[1] for row in result.all()}

    result = await db.execute(
        select(Alert.module, func.count(Alert.id))
        .where(Alert.status == "new")
        .group_by(Alert.module)
    )
    by_module = {row[0]: row[1] for row in result.all()}

    return {"by_tier": by_tier, "by_module": by_module}
