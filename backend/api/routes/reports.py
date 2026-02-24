from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.ai_engine import ai_engine
from backend.core.database import Report, Signal, get_session
from backend.core.schemas import (
    ACHRequest,
    BLUFBriefRequest,
    FullIntelReportRequest,
    KeyAssumptionsCheckRequest,
    ReportCreate,
    ReportGenerateRequest,
    ReportResponse,
)

router = APIRouter(prefix="/reports", tags=["reports"])


def _report_to_response(r: Report) -> ReportResponse:
    return ReportResponse(
        id=r.id,
        module=r.module,
        title=r.title,
        content_md=r.content_md,
        ai_generated=r.ai_generated,
        entity_ids=json.loads(r.entity_ids) if r.entity_ids else [],
        created_at=r.created_at,
    )


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    module: str = Query(""),
    limit: int = Query(20, le=100),
    db: AsyncSession = Depends(get_session),
):
    stmt = select(Report)
    if module:
        stmt = stmt.where(Report.module == module)
    stmt = stmt.order_by(Report.created_at.desc()).limit(limit)
    result = await db.execute(stmt)
    return [_report_to_response(r) for r in result.scalars().all()]


@router.post("", response_model=ReportResponse)
async def create_report(
    body: ReportCreate,
    db: AsyncSession = Depends(get_session),
):
    report = Report(
        module=body.module,
        title=body.title,
        content_md=body.content_md,
        ai_generated=body.ai_generated,
        entity_ids=json.dumps(body.entity_ids),
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)


@router.post("/generate", response_model=ReportResponse)
async def generate_ai_report(
    body: ReportGenerateRequest,
    db: AsyncSession = Depends(get_session),
):
    """Generate an AI-powered intelligence brief from recent signals."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=body.time_window_hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if body.module:
        stmt = stmt.where(Signal.module == body.module)
    elif body.include_modules:
        stmt = stmt.where(Signal.module.in_(body.include_modules))

    stmt = stmt.order_by(Signal.severity.desc(), Signal.timestamp.desc()).limit(50)
    result = await db.execute(stmt)
    signals = result.scalars().all()

    if not signals:
        raise HTTPException(status_code=404, detail="No signals found in time window")

    signal_dicts = [
        {
            "module": s.module,
            "category": s.category,
            "severity": s.severity,
            "location": s.location,
            "timestamp": str(s.timestamp),
            "summary": s.summary,
        }
        for s in signals
    ]

    content = await ai_engine.generate_threat_brief(
        signal_dicts, module=body.module, focus=body.focus
    )

    title = f"AI Brief: {body.focus or body.module or 'Cross-Module'} — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    report = Report(
        module=body.module or "cross-module",
        title=title,
        content_md=content,
        ai_generated=True,
        entity_ids="[]",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)


@router.post("/generate-bluf", response_model=ReportResponse)
async def generate_bluf_brief(
    body: BLUFBriefRequest,
    db: AsyncSession = Depends(get_session),
):
    """Generate an IC-standard BLUF intelligence brief."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=body.time_window_hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if body.module:
        stmt = stmt.where(Signal.module == body.module)
    elif body.include_modules:
        stmt = stmt.where(Signal.module.in_(body.include_modules))

    stmt = stmt.order_by(Signal.severity.desc(), Signal.timestamp.desc()).limit(50)
    result = await db.execute(stmt)
    signals = result.scalars().all()

    if not signals:
        raise HTTPException(status_code=404, detail="No signals found in time window")

    signal_dicts = [
        {"module": s.module, "category": s.category, "severity": s.severity,
         "location": s.location, "timestamp": str(s.timestamp), "summary": s.summary}
        for s in signals
    ]

    content = await ai_engine.generate_bluf_brief(
        signal_dicts, module=body.module, focus=body.focus
    )

    title = f"BLUF Brief: {body.focus or body.module or 'Cross-Module'} — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    report = Report(
        module=body.module or "cross-module",
        title=title,
        content_md=content,
        ai_generated=True,
        entity_ids="[]",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)


@router.post("/ach", response_model=ReportResponse)
async def run_ach_analysis(
    body: ACHRequest,
    db: AsyncSession = Depends(get_session),
):
    """Run Analysis of Competing Hypotheses (ACH) — a Structured Analytic Technique."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=body.time_window_hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if body.include_modules:
        stmt = stmt.where(Signal.module.in_(body.include_modules))

    stmt = stmt.order_by(Signal.severity.desc(), Signal.timestamp.desc()).limit(50)
    result = await db.execute(stmt)
    signals = result.scalars().all()

    evidence = [
        {"module": s.module, "category": s.category, "severity": s.severity,
         "location": s.location, "timestamp": str(s.timestamp), "summary": s.summary}
        for s in signals
    ]

    content = await ai_engine.run_ach(body.hypotheses, evidence, body.context)

    title = f"ACH Analysis: {body.context[:60] or 'Competing Hypotheses'} — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    report = Report(
        module="cross-module",
        title=title,
        content_md=content,
        ai_generated=True,
        entity_ids="[]",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)


@router.post("/key-assumptions-check", response_model=ReportResponse)
async def run_key_assumptions_check(
    body: KeyAssumptionsCheckRequest,
    db: AsyncSession = Depends(get_session),
):
    """Run a Key Assumptions Check on an existing assessment."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=body.time_window_hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if body.include_modules:
        stmt = stmt.where(Signal.module.in_(body.include_modules))

    stmt = stmt.order_by(Signal.severity.desc(), Signal.timestamp.desc()).limit(50)
    result = await db.execute(stmt)
    signals = result.scalars().all()

    signal_dicts = [
        {"module": s.module, "category": s.category, "severity": s.severity,
         "location": s.location, "timestamp": str(s.timestamp), "summary": s.summary}
        for s in signals
    ]

    content = await ai_engine.check_key_assumptions(body.assessment, signal_dicts)

    title = f"Key Assumptions Check — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    report = Report(
        module="cross-module",
        title=title,
        content_md=content,
        ai_generated=True,
        entity_ids="[]",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)


@router.post("/generate-full", response_model=ReportResponse)
async def generate_full_intel_report(
    body: FullIntelReportRequest,
    db: AsyncSession = Depends(get_session),
):
    """Generate a comprehensive multi-audience intelligence report."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=body.time_window_hours)
    stmt = select(Signal).where(Signal.timestamp >= cutoff)

    if body.include_modules:
        stmt = stmt.where(Signal.module.in_(body.include_modules))

    stmt = stmt.order_by(Signal.severity.desc(), Signal.timestamp.desc()).limit(100)
    result = await db.execute(stmt)
    signals = result.scalars().all()

    if not signals:
        raise HTTPException(status_code=404, detail="No signals found in time window")

    signal_dicts = [
        {
            "module": s.module,
            "category": s.category,
            "severity": s.severity,
            "location": s.location,
            "timestamp": str(s.timestamp),
            "summary": s.summary,
        }
        for s in signals
    ]

    params = body.model_dump()
    content = await ai_engine.generate_full_intel_report(params, signal_dicts)

    title = body.title or f"Full Intel Report — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    report = Report(
        module="cross-module",
        title=title,
        content_md=content,
        ai_generated=True,
        entity_ids="[]",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return _report_to_response(report)
