"""Crisis analysis module — ingest signals, run scoring, generate alerts.

Orchestrates the scoring engine and applies configurable thresholds to
produce actionable alerts when crisis indicators cross defined limits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from backend.modules.base import (
    BaseModule,
    ModuleAlert,
    ModuleResult,
    ModuleStatus,
    RiskTier,
)
from backend.modules.crisis.scoring import (
    CrisisScore,
    IndicatorCategory,
    get_max_possible_score,
    score_indicators,
)


# ── thresholds ────────────────────────────────────

@dataclass
class CrisisThresholds:
    """Configurable alert thresholds for crisis scoring."""
    critical: float = 40.0     # total score >= this → critical alert
    high: float = 25.0         # total score >= this → high alert
    medium: float = 12.0       # total score >= this → medium alert
    category_critical: float = 18.0  # any single category >= this → alert
    category_high: float = 12.0


DEFAULT_THRESHOLDS = CrisisThresholds()


# ── module ────────────────────────────────────────

class CrisisModule(BaseModule):
    """Ingest crisis-related signals, score them, and emit alerts."""

    def __init__(
        self,
        *,
        thresholds: CrisisThresholds | None = None,
        enabled: bool = True,
    ) -> None:
        super().__init__("crisis", enabled=enabled)
        self.thresholds = thresholds or DEFAULT_THRESHOLDS
        self._max_score = get_max_possible_score()
        self._history: list[CrisisScore] = []

    async def process(self, data: dict[str, Any]) -> ModuleResult:
        """Process a batch of crisis signals.

        Parameters
        ----------
        data:
            Must contain ``signals``: list[dict] where each dict has
            ``category``, ``indicator``, ``severity``.
            Optionally ``region`` (str) for labelling.
        """
        self.status = ModuleStatus.RUNNING
        alerts: list[ModuleAlert] = []
        errors: list[str] = []

        signals = data.get("signals", [])
        region = data.get("region", "unknown")

        if not signals:
            self._record_run()
            return ModuleResult(module=self.name, success=True)

        try:
            score = score_indicators(signals)
            self._history.append(score)

            # Normalise to 0-100 for the alert risk_score
            norm_score = min((score.total_score / self._max_score) * 100, 100.0)

            # Total-score threshold alerts
            alerts.extend(self._check_total_thresholds(score, norm_score, region))

            # Per-category threshold alerts
            alerts.extend(self._check_category_thresholds(score, region))

            self._record_run()
            self.status = ModuleStatus.IDLE

            return ModuleResult(
                module=self.name,
                success=True,
                alerts=alerts,
                data={
                    "region": region,
                    "total_score": score.total_score,
                    "normalised_score": round(norm_score, 2),
                    "category_scores": score.category_scores,
                    "active_indicators": score.active_indicators,
                },
            )

        except Exception as exc:
            msg = f"Crisis scoring failed: {exc}"
            self._record_error(msg)
            errors.append(msg)
            return ModuleResult(module=self.name, success=False, errors=errors)

    # ── threshold checks ──────────────────────────

    def _check_total_thresholds(
        self,
        score: CrisisScore,
        norm_score: float,
        region: str,
    ) -> list[ModuleAlert]:
        alerts: list[ModuleAlert] = []
        total = score.total_score

        if total >= self.thresholds.critical:
            alerts.append(ModuleAlert(
                module=self.name,
                alert_type="crisis_threshold",
                risk_score=norm_score,
                risk_tier=RiskTier.CRITICAL,
                description=(
                    f"CRITICAL crisis score {total:.1f} in {region}. "
                    f"{score.active_indicators} indicators active."
                ),
                metadata={"region": region, "category_scores": score.category_scores},
            ))
        elif total >= self.thresholds.high:
            alerts.append(ModuleAlert(
                module=self.name,
                alert_type="crisis_threshold",
                risk_score=norm_score,
                risk_tier=RiskTier.HIGH,
                description=(
                    f"HIGH crisis score {total:.1f} in {region}. "
                    f"{score.active_indicators} indicators active."
                ),
                metadata={"region": region, "category_scores": score.category_scores},
            ))
        elif total >= self.thresholds.medium:
            alerts.append(ModuleAlert(
                module=self.name,
                alert_type="crisis_threshold",
                risk_score=norm_score,
                risk_tier=RiskTier.MEDIUM,
                description=(
                    f"Elevated crisis score {total:.1f} in {region}. "
                    f"{score.active_indicators} indicators active."
                ),
                metadata={"region": region, "category_scores": score.category_scores},
            ))

        return alerts

    def _check_category_thresholds(
        self,
        score: CrisisScore,
        region: str,
    ) -> list[ModuleAlert]:
        alerts: list[ModuleAlert] = []

        for cat_name, cat_total in score.category_scores.items():
            if cat_total >= self.thresholds.category_critical:
                alerts.append(ModuleAlert(
                    module=self.name,
                    alert_type="category_spike",
                    risk_score=min(cat_total / self.thresholds.category_critical * 75, 100.0),
                    risk_tier=RiskTier.CRITICAL,
                    description=(
                        f"CRITICAL {cat_name} spike ({cat_total:.1f}) in {region}."
                    ),
                    metadata={"region": region, "category": cat_name, "score": cat_total},
                ))
            elif cat_total >= self.thresholds.category_high:
                alerts.append(ModuleAlert(
                    module=self.name,
                    alert_type="category_spike",
                    risk_score=min(cat_total / self.thresholds.category_critical * 75, 100.0),
                    risk_tier=RiskTier.HIGH,
                    description=(
                        f"HIGH {cat_name} level ({cat_total:.1f}) in {region}."
                    ),
                    metadata={"region": region, "category": cat_name, "score": cat_total},
                ))

        return alerts

    @property
    def score_history(self) -> list[CrisisScore]:
        """Access scoring history for trend analysis."""
        return list(self._history)
