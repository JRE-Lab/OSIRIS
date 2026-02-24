"""Base module interface for all OSIRIS intelligence modules."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ModuleStatus(str, Enum):
    """Operational status of a module."""
    IDLE = "idle"
    RUNNING = "running"
    ERROR = "error"
    DISABLED = "disabled"


class RiskTier(str, Enum):
    """Standardised risk tiers used across all modules."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ModuleAlert:
    """Standardised alert produced by any module."""
    module: str
    alert_type: str
    risk_score: float          # 0-100
    risk_tier: RiskTier
    description: str
    entity_ids: list[int] = field(default_factory=list)
    signal_ids: list[int] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ModuleResult:
    """Standardised result envelope returned by module processing."""
    module: str
    success: bool
    alerts: list[ModuleAlert] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    processed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class BaseModule(ABC):
    """Abstract base class that every OSIRIS intelligence module must implement.

    Provides a uniform interface for the pipeline orchestrator: initialise,
    process incoming data, inspect health, and shut down gracefully.
    """

    def __init__(self, name: str, *, enabled: bool = True) -> None:
        self.name = name
        self.enabled = enabled
        self.status = ModuleStatus.IDLE if enabled else ModuleStatus.DISABLED
        self.logger = logging.getLogger(f"osiris.modules.{name}")
        self._last_run: datetime | None = None
        self._run_count: int = 0
        self._error_count: int = 0

    # ── lifecycle ──────────────────────────────────

    async def initialise(self) -> None:
        """Called once at startup.  Override for heavy setup (models, DB pools)."""
        self.logger.info("Module '%s' initialised", self.name)

    async def shutdown(self) -> None:
        """Called once at shutdown.  Override to release resources."""
        self.logger.info("Module '%s' shut down", self.name)

    # ── core processing ───────────────────────────

    @abstractmethod
    async def process(self, data: dict[str, Any]) -> ModuleResult:
        """Process incoming data and return a result envelope.

        Parameters
        ----------
        data:
            Arbitrary dict whose shape is module-specific.  The pipeline
            orchestrator is responsible for routing the right payload to
            the right module.

        Returns
        -------
        ModuleResult containing alerts, extracted data, and any errors.
        """
        ...

    # ── health ────────────────────────────────────

    def health(self) -> dict[str, Any]:
        """Return a serialisable health snapshot."""
        return {
            "name": self.name,
            "status": self.status.value,
            "enabled": self.enabled,
            "last_run": self._last_run.isoformat() if self._last_run else None,
            "run_count": self._run_count,
            "error_count": self._error_count,
        }

    # ── helpers ───────────────────────────────────

    def _record_run(self) -> None:
        """Update bookkeeping after a successful run."""
        self._last_run = datetime.now(timezone.utc)
        self._run_count += 1

    def _record_error(self, error: str) -> None:
        """Update bookkeeping after a failed run."""
        self._error_count += 1
        self.status = ModuleStatus.ERROR
        self.logger.error("Module '%s' error: %s", self.name, error)

    @staticmethod
    def classify_risk(score: float) -> RiskTier:
        """Map a 0-100 score to a standard risk tier."""
        if score >= 75:
            return RiskTier.CRITICAL
        if score >= 50:
            return RiskTier.HIGH
        if score >= 25:
            return RiskTier.MEDIUM
        return RiskTier.LOW
