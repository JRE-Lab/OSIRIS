from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    event,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship

from backend.core.config import settings


engine = create_async_engine(settings.database_url, echo=settings.sql_echo, future=True)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JSONField(Text):
    """Store JSON as text in SQLite, auto-serialize/deserialize."""
    pass


# ──────────────────────────────────────────────
# Core Entity System
# ──────────────────────────────────────────────

class Entity(Base):
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(500), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False, index=True)  # person|org|wallet|vessel|frequency|ip|country
    aliases = Column(Text, default="[]")  # JSON array
    metadata_ = Column("metadata", Text, default="{}")  # JSON object
    module_source = Column(String(50), nullable=False)
    first_seen = Column(DateTime, default=_utcnow)
    last_seen = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    created_at = Column(DateTime, default=_utcnow)

    # Relationships
    source_relationships = relationship("Relationship", foreign_keys="Relationship.source_entity_id", back_populates="source_entity")
    target_relationships = relationship("Relationship", foreign_keys="Relationship.target_entity_id", back_populates="target_entity")

    def get_aliases(self) -> list[str]:
        return json.loads(self.aliases) if self.aliases else []

    def get_metadata(self) -> dict[str, Any]:
        return json.loads(self.metadata_) if self.metadata_ else {}


class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False, index=True)
    target_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False, index=True)
    rel_type = Column(String(100), nullable=False)  # financial|organizational|operational|communication|...
    confidence = Column(Float, default=0.5)  # 0.0 - 1.0
    evidence = Column(Text, default="[]")  # JSON array of evidence strings
    module_source = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    source_entity = relationship("Entity", foreign_keys=[source_entity_id], back_populates="source_relationships")
    target_entity = relationship("Entity", foreign_keys=[target_entity_id], back_populates="target_relationships")


# ──────────────────────────────────────────────
# Intelligence Signals
# ──────────────────────────────────────────────

class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    module = Column(String(50), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    severity = Column(Integer, default=1)  # 1-5
    location = Column(String(500), default="")
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    summary = Column(Text, nullable=False)
    raw_data = Column(Text, default="{}")  # JSON
    entity_ids = Column(Text, default="[]")  # JSON array of entity IDs
    feed_source = Column(String(100), default="")
    created_at = Column(DateTime, default=_utcnow)


# ──────────────────────────────────────────────
# Alerts
# ──────────────────────────────────────────────

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    module = Column(String(50), nullable=False, index=True)
    alert_type = Column(String(100), nullable=False)
    risk_score = Column(Float, default=0.0)  # 0-100
    risk_tier = Column(String(20), default="low")  # low|medium|high|critical
    description = Column(Text, nullable=False)
    entity_ids = Column(Text, default="[]")  # JSON
    signal_ids = Column(Text, default="[]")  # JSON
    status = Column(String(20), default="new", index=True)  # new|reviewed|dismissed
    created_at = Column(DateTime, default=_utcnow)


# ──────────────────────────────────────────────
# Reports
# ──────────────────────────────────────────────

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    module = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    content_md = Column(Text, nullable=False)
    ai_generated = Column(Boolean, default=False)
    entity_ids = Column(Text, default="[]")  # JSON
    created_at = Column(DateTime, default=_utcnow)


# ──────────────────────────────────────────────
# Module-Specific Tables
# ──────────────────────────────────────────────

class FinintTransaction(Base):
    __tablename__ = "finint_transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tx_id = Column(String(100), unique=True, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    sender = Column(String(200), nullable=False)
    receiver = Column(String(200), nullable=False)
    sender_jurisdiction = Column(String(10), default="")
    receiver_jurisdiction = Column(String(10), default="")
    description = Column(Text, default="")
    entity_ids = Column(Text, default="[]")


class CryptoAddress(Base):
    __tablename__ = "crypto_addresses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    address = Column(String(200), unique=True, nullable=False, index=True)
    currency = Column(String(10), nullable=False)  # BTC|ETH
    context = Column(Text, default="[]")  # JSON array
    risk_score = Column(Float, default=0.0)
    risk_tier = Column(String(20), default="low")
    tx_count = Column(Integer, default=0)
    total_in = Column(Float, default=0.0)
    total_out = Column(Float, default=0.0)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)


class MasintSignature(Base):
    __tablename__ = "masint_signatures"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_class = Column(String(100), nullable=False)
    features = Column(Text, default="{}")  # JSON
    sample_rate = Column(Integer, default=2000)
    duration = Column(Float, default=1.0)
    classification_confidence = Column(Float, default=0.0)
    raw_signal_path = Column(String(500), default="")
    created_at = Column(DateTime, default=_utcnow)


class SigintIntercept(Base):
    __tablename__ = "sigint_intercepts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    frequency_mhz = Column(Float, nullable=False)
    modulation = Column(String(50), default="")
    service = Column(String(100), default="")
    classification = Column(String(20), default="")  # COMINT|ELINT
    rssi_dbm = Column(Float, nullable=True)
    notes = Column(Text, default="")
    decoded_data = Column(Text, default="{}")  # JSON


class DisinfoNarrative(Base):
    __tablename__ = "disinfo_narratives"

    id = Column(Integer, primary_key=True, autoincrement=True)
    narrative_tag = Column(String(200), nullable=False, index=True)
    primary_claim = Column(Text, nullable=False)
    platforms = Column(Text, default="[]")  # JSON array
    first_seen = Column(DateTime, nullable=True)
    post_count = Column(Integer, default=0)
    engagement_total = Column(Integer, default=0)
    fact_check_verdict = Column(String(50), default="")  # true|false|mixed|unverified
    created_at = Column(DateTime, default=_utcnow)


class SupplyChainSupplier(Base):
    __tablename__ = "supply_chain_suppliers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    country = Column(String(100), nullable=False)
    sector = Column(String(100), default="")
    risk_score = Column(Float, default=0.0)
    risk_tier = Column(String(20), default="low")
    concentration_share = Column(Float, default=0.0)
    sanctions_flag = Column(Boolean, default=False)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)


class SocialNetworkNode(Base):
    __tablename__ = "social_network_nodes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    platform = Column(String(50), nullable=False)
    account_name = Column(String(200), nullable=False)
    degree_centrality = Column(Float, default=0.0)
    betweenness_centrality = Column(Float, default=0.0)
    community_id = Column(Integer, nullable=True)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)


class WmdFacility(Base):
    __tablename__ = "wmd_facilities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    facility_type = Column(String(50), nullable=False)  # nuclear|chemical|biological|missile|dual_use
    country = Column(String(100), nullable=False)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    status = Column(String(50), default="suspected")  # suspected|confirmed|active|dismantled
    risk_score = Column(Float, default=0.0)
    threat_level = Column(String(20), default="routine")  # routine|elevated|high|imminent
    last_activity = Column(DateTime, nullable=True)
    monitoring_priority = Column(Integer, default=2)  # 1=highest, 5=lowest
    notes = Column(Text, default="")
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)


class WmdIndicator(Base):
    __tablename__ = "wmd_indicators"

    id = Column(Integer, primary_key=True, autoincrement=True)
    facility_id = Column(Integer, ForeignKey("wmd_facilities.id"), nullable=True)
    indicator_type = Column(String(50), nullable=False)  # procurement|construction|testing|transport|personnel|emissions|financial
    facility_type = Column(String(50), default="dual_use")
    description = Column(Text, nullable=False)
    confidence = Column(Float, default=0.5)
    severity = Column(Integer, default=3)
    country = Column(String(100), default="")
    status = Column(String(20), default="new")  # new|confirmed|dismissed
    detected_at = Column(DateTime, default=_utcnow)
    created_at = Column(DateTime, default=_utcnow)


class CounterIntelPersonnel(Base):
    __tablename__ = "counterintel_personnel"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    department = Column(String(100), default="")
    clearance = Column(String(50), default="Unclassified")  # Unclassified|Confidential|Secret|Top Secret
    risk_score = Column(Float, default=0.0)
    alert_count = Column(Integer, default=0)
    last_activity = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow)


class CounterIntelAccessLog(Base):
    __tablename__ = "counterintel_access_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # login|file_access|usb_insert|data_transfer
    status = Column(String(20), default="success")  # success|failed
    asset_id = Column(String(100), default="")
    asset_path = Column(String(500), default="")
    bytes_out = Column(Integer, default=0)
    flagged = Column(Boolean, default=False)
    timestamp = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=_utcnow)


class GeospatialROI(Base):
    __tablename__ = "geospatial_rois"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    bbox = Column(Text, nullable=False)  # JSON: {west, south, east, north}
    crs = Column(String(50), default="EPSG:4326")
    imagery_before = Column(Text, default="{}")  # JSON
    imagery_after = Column(Text, default="{}")  # JSON
    analysis_method = Column(String(50), default="nir_diff")
    threshold = Column(Float, default=150.0)
    change_detected = Column(Boolean, default=False)
    change_area_km2 = Column(Float, default=0.0)
    last_checked = Column(DateTime, nullable=True)
    alert_enabled = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)


# ──────────────────────────────────────────────
# Database lifecycle
# ──────────────────────────────────────────────

async def init_db():
    """Create all tables."""
    if engine.url.get_backend_name() == "sqlite" and engine.url.database:
        Path(engine.url.database).parent.mkdir(parents=True, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """Dependency for FastAPI route injection."""
    async with async_session() as session:
        yield session
