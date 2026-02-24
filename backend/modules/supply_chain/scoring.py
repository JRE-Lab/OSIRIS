"""Supply-chain risk scoring model.

Ported from supply-chain-vulnerability-analysis-lab.  Implements a
weighted-factor risk model with five dimensions:

| Factor         | Weight |
|----------------|--------|
| Geographic     |   30 % |
| Transit        |   15 % |
| Concentration  |   20 % |
| Reliability    |   15 % |
| Sanctions      |   20 % |

Each factor is scored 0-100.  The composite score is the weighted sum,
mapped to three tiers:

- **Low**      :   0 -- 33
- **Moderate** :  33 -- 66
- **High**     :  66 -- 100
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SupplyChainRiskTier(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


# ── factor weights (must sum to 1.0) ─────────────

FACTOR_WEIGHTS: dict[str, float] = {
    "geographic": 0.30,
    "transit": 0.15,
    "concentration": 0.20,
    "reliability": 0.15,
    "sanctions": 0.20,
}

# Tier thresholds
TIER_MODERATE: float = 33.0
TIER_HIGH: float = 66.0


# ── data structures ───────────────────────────────

@dataclass
class FactorScore:
    """Score for a single risk factor."""
    name: str
    raw_score: float       # 0-100
    weight: float
    weighted_score: float  # raw_score * weight


@dataclass
class SupplyChainRiskScore:
    """Composite supply-chain risk assessment."""
    entity: str
    composite_score: float
    tier: SupplyChainRiskTier
    factors: list[FactorScore] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


# ── scoring engine ────────────────────────────────

def classify_tier(score: float) -> SupplyChainRiskTier:
    """Map composite score to risk tier."""
    if score >= TIER_HIGH:
        return SupplyChainRiskTier.HIGH
    if score >= TIER_MODERATE:
        return SupplyChainRiskTier.MODERATE
    return SupplyChainRiskTier.LOW


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def score_entity(
    entity: str,
    *,
    geographic: float = 0.0,
    transit: float = 0.0,
    concentration: float = 0.0,
    reliability: float = 0.0,
    sanctions: float = 0.0,
    metadata: dict[str, Any] | None = None,
) -> SupplyChainRiskScore:
    """Compute weighted supply-chain risk score for an entity.

    Parameters
    ----------
    entity:
        Name or ID of the supplier / route / node being assessed.
    geographic:
        Geographic risk (0-100): political instability, natural disaster
        exposure, infrastructure quality.
    transit:
        Transit risk (0-100): route length, chokepoint exposure,
        piracy risk, modal complexity.
    concentration:
        Concentration risk (0-100): single-source dependency,
        market share of top supplier.
    reliability:
        Reliability risk (0-100): historical on-time delivery,
        quality defect rate, communication responsiveness.
    sanctions:
        Sanctions / compliance risk (0-100): entity on sanctions lists,
        export-control exposure, dual-use concerns.

    Returns
    -------
    SupplyChainRiskScore with composite, tier, and per-factor breakdown.
    """
    raw_scores: dict[str, float] = {
        "geographic": _clamp(geographic),
        "transit": _clamp(transit),
        "concentration": _clamp(concentration),
        "reliability": _clamp(reliability),
        "sanctions": _clamp(sanctions),
    }

    factors: list[FactorScore] = []
    composite = 0.0

    for factor_name, weight in FACTOR_WEIGHTS.items():
        raw = raw_scores[factor_name]
        weighted = raw * weight
        composite += weighted
        factors.append(FactorScore(
            name=factor_name,
            raw_score=raw,
            weight=weight,
            weighted_score=round(weighted, 2),
        ))

    composite = round(_clamp(composite), 2)

    return SupplyChainRiskScore(
        entity=entity,
        composite_score=composite,
        tier=classify_tier(composite),
        factors=factors,
        metadata=metadata or {},
    )


def score_entities_batch(
    entities: list[dict[str, Any]],
) -> list[SupplyChainRiskScore]:
    """Score multiple entities from a list of dicts.

    Each dict must contain ``entity`` (str) and factor scores as keys
    matching the factor names (``geographic``, ``transit``,
    ``concentration``, ``reliability``, ``sanctions``).

    Returns
    -------
    List sorted by composite_score descending.
    """
    results: list[SupplyChainRiskScore] = []
    for e in entities:
        results.append(score_entity(
            entity=e.get("entity", ""),
            geographic=float(e.get("geographic", 0)),
            transit=float(e.get("transit", 0)),
            concentration=float(e.get("concentration", 0)),
            reliability=float(e.get("reliability", 0)),
            sanctions=float(e.get("sanctions", 0)),
            metadata=e.get("metadata"),
        ))
    results.sort(key=lambda r: r.composite_score, reverse=True)
    return results


def filter_by_tier(
    scores: list[SupplyChainRiskScore],
    tier: SupplyChainRiskTier,
) -> list[SupplyChainRiskScore]:
    """Return only scores matching the requested tier."""
    return [s for s in scores if s.tier == tier]
