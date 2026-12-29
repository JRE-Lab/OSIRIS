from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Entity Schemas
# ──────────────────────────────────────────────

class EntityCreate(BaseModel):
    name: str
    entity_type: str  # person|org|wallet|vessel|frequency|ip|country
    aliases: list[str] = []
    metadata: dict[str, Any] = {}
    module_source: str


class EntityResponse(BaseModel):
    id: int
    name: str
    entity_type: str
    aliases: list[str]
    metadata: dict[str, Any]
    module_source: str
    first_seen: datetime
    last_seen: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class RelationshipCreate(BaseModel):
    source_entity_id: int
    target_entity_id: int
    rel_type: str
    confidence: float = 0.5
    evidence: list[str] = []
    module_source: str


class RelationshipResponse(BaseModel):
    id: int
    source_entity_id: int
    target_entity_id: int
    rel_type: str
    confidence: float
    evidence: list[str]
    module_source: str
    created_at: datetime

    class Config:
        from_attributes = True


# ──────────────────────────────────────────────
# Signal Schemas
# ──────────────────────────────────────────────

class SignalCreate(BaseModel):
    module: str
    category: str
    severity: int = Field(ge=1, le=5, default=1)
    location: str = ""
    lat: float | None = None
    lon: float | None = None
    timestamp: datetime
    summary: str
    raw_data: dict[str, Any] = {}
    entity_ids: list[int] = []
    feed_source: str = ""


class SignalResponse(BaseModel):
    id: int
    module: str
    category: str
    severity: int
    location: str
    lat: float | None
    lon: float | None
    timestamp: datetime
    summary: str
    raw_data: dict[str, Any]
    entity_ids: list[int]
    feed_source: str
    created_at: datetime

    class Config:
        from_attributes = True


# ──────────────────────────────────────────────
# Alert Schemas
# ──────────────────────────────────────────────

class AlertCreate(BaseModel):
    module: str
    alert_type: str
    risk_score: float = Field(ge=0, le=100, default=0)
    risk_tier: str = "low"  # low|medium|high|critical
    description: str
    entity_ids: list[int] = []
    signal_ids: list[int] = []


class AlertResponse(BaseModel):
    id: int
    module: str
    alert_type: str
    risk_score: float
    risk_tier: str
    description: str
    entity_ids: list[int]
    signal_ids: list[int]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AlertStatusUpdate(BaseModel):
    status: str  # new|reviewed|dismissed


# ──────────────────────────────────────────────
# Report Schemas
# ──────────────────────────────────────────────

class ReportCreate(BaseModel):
    module: str
    title: str
    content_md: str
    ai_generated: bool = False
    entity_ids: list[int] = []


class ReportResponse(BaseModel):
    id: int
    module: str
    title: str
    content_md: str
    ai_generated: bool
    entity_ids: list[int]
    created_at: datetime

    class Config:
        from_attributes = True


class ReportGenerateRequest(BaseModel):
    module: str = ""  # empty = cross-module
    focus: str = ""  # optional focus topic
    include_modules: list[str] = []  # which modules to include
    time_window_hours: int = 24


class FullIntelReportRequest(BaseModel):
    title: str = ""
    area_topic: str = ""
    time_window_hours: int = 72
    forecast_horizon: str = "30 days"
    kiq_1: str = ""
    kiq_2: str = ""
    kiq_3: str = ""
    kiq_4: str = ""
    kiq_5: str = ""
    decision_dod: str = ""
    decision_tactical: str = ""
    decision_investor: str = ""
    decision_executive: str = ""
    constraints: str = ""
    geographic_scope: str = ""
    emphasis: list[str] = []  # e.g. ["cyber", "economic", "military"]
    include_modules: list[str] = []


# ──────────────────────────────────────────────
# SAT (Structured Analytic Techniques)
# ──────────────────────────────────────────────

class ACHRequest(BaseModel):
    hypotheses: list[str]  # 2-6 competing hypotheses
    context: str = ""
    include_modules: list[str] = []
    time_window_hours: int = 72


class KeyAssumptionsCheckRequest(BaseModel):
    assessment: str  # existing assessment text to evaluate
    include_modules: list[str] = []
    time_window_hours: int = 72


class BLUFBriefRequest(BaseModel):
    module: str = ""
    focus: str = ""
    include_modules: list[str] = []
    time_window_hours: int = 24


# ──────────────────────────────────────────────
# Dashboard
# ──────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_entities: int = 0
    total_signals: int = 0
    total_alerts: int = 0
    alerts_by_tier: dict[str, int] = {}
    signals_by_module: dict[str, int] = {}
    recent_alerts: list[AlertResponse] = []
    feed_status: dict[str, str] = {}
    threat_level: float = 0.0  # 0-100 composite


# ──────────────────────────────────────────────
# Feed Schemas
# ──────────────────────────────────────────────

class FeedStatus(BaseModel):
    name: str
    enabled: bool
    status: str  # connected|sample|error|disabled|idle
    last_fetch: datetime | None = None
    signal_count: int = 0
    error_message: str = ""
