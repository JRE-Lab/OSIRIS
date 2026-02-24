"""Weighted indicator scoring for crisis early-warning.

Ported from crisis-early-warning-fusion-lab.  Three indicator categories,
each with sub-indicators and domain-expert weights.  The composite score
is the sum of (severity * category_weight) across all active indicators.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ── indicator taxonomy ────────────────────────────

class IndicatorCategory(str, Enum):
    CIVIL_UNREST = "civil_unrest"
    HUMANITARIAN_STRESS = "humanitarian_stress"
    ECONOMIC_SHOCK = "economic_shock"


@dataclass(frozen=True)
class SubIndicator:
    """A single measurable sub-indicator within a category."""
    name: str
    weight: float          # domain-expert weight within category


# Category definitions with sub-indicator weights
CATEGORY_INDICATORS: dict[IndicatorCategory, list[SubIndicator]] = {
    IndicatorCategory.CIVIL_UNREST: [
        SubIndicator("protest", 2.0),
        SubIndicator("violence", 3.0),
        SubIndicator("governance", 1.5),
    ],
    IndicatorCategory.HUMANITARIAN_STRESS: [
        SubIndicator("drought", 2.5),
        SubIndicator("health", 2.0),
        SubIndicator("displacement", 2.0),
    ],
    IndicatorCategory.ECONOMIC_SHOCK: [
        SubIndicator("inflation", 2.5),
        SubIndicator("currency", 2.0),
        SubIndicator("employment", 1.5),
    ],
}


# ── scoring engine ────────────────────────────────

@dataclass
class IndicatorScore:
    """Score computed for a single sub-indicator."""
    category: IndicatorCategory
    indicator: str
    severity: float        # 0-10 raw severity from signal
    weight: float          # sub-indicator weight
    weighted_score: float  # severity * weight


@dataclass
class CrisisScore:
    """Composite crisis score for a region / time window."""
    total_score: float = 0.0
    category_scores: dict[str, float] = field(default_factory=dict)
    indicator_scores: list[IndicatorScore] = field(default_factory=list)
    active_indicators: int = 0


def score_indicators(signals: list[dict[str, Any]]) -> CrisisScore:
    """Compute a weighted crisis score from a batch of signals.

    Parameters
    ----------
    signals:
        Each dict must contain:
        - ``category`` : one of "civil_unrest", "humanitarian_stress",
          "economic_shock"
        - ``indicator`` : sub-indicator name (e.g. "protest", "drought")
        - ``severity``  : float 0-10

    Returns
    -------
    CrisisScore with total, per-category, and per-indicator breakdowns.
    """
    result = CrisisScore()
    category_totals: dict[str, float] = {}

    for sig in signals:
        cat_str = sig.get("category", "")
        indicator_name = sig.get("indicator", "")
        severity = float(sig.get("severity", 0.0))

        # Resolve category enum
        try:
            category = IndicatorCategory(cat_str)
        except ValueError:
            continue  # unknown category — skip

        # Look up sub-indicator weight
        sub_indicators = CATEGORY_INDICATORS.get(category, [])
        matched = next((si for si in sub_indicators if si.name == indicator_name), None)
        if matched is None:
            continue  # unknown sub-indicator — skip

        weighted = severity * matched.weight

        indicator_score = IndicatorScore(
            category=category,
            indicator=indicator_name,
            severity=severity,
            weight=matched.weight,
            weighted_score=weighted,
        )
        result.indicator_scores.append(indicator_score)
        result.active_indicators += 1

        category_totals[category.value] = category_totals.get(category.value, 0.0) + weighted

    result.category_scores = category_totals
    result.total_score = sum(category_totals.values())
    return result


def get_max_possible_score() -> float:
    """Return the theoretical maximum score (all indicators at severity 10)."""
    total = 0.0
    for subs in CATEGORY_INDICATORS.values():
        for si in subs:
            total += 10.0 * si.weight
    return total
