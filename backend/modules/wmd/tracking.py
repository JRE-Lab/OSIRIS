"""WMD / CBRNE proliferation tracking module.

Monitors nuclear, chemical, biological, and missile proliferation indicators
including facility activity, dual-use procurement, and transport patterns.
Produces risk-scored I&W (Indicators & Warnings) assessments.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class FacilityType(str, Enum):
    NUCLEAR = "nuclear"
    CHEMICAL = "chemical"
    BIOLOGICAL = "biological"
    MISSILE = "missile"
    DUAL_USE = "dual_use"


class IndicatorType(str, Enum):
    PROCUREMENT = "procurement"
    CONSTRUCTION = "construction"
    TESTING = "testing"
    TRANSPORT = "transport"
    PERSONNEL = "personnel"
    EMISSIONS = "emissions"
    FINANCIAL = "financial"


class ThreatLevel(str, Enum):
    ROUTINE = "routine"
    ELEVATED = "elevated"
    HIGH = "high"
    IMMINENT = "imminent"


# ── I&W Indicator weights by category ───────────────

INDICATOR_WEIGHTS: dict[IndicatorType, float] = {
    IndicatorType.PROCUREMENT: 2.0,
    IndicatorType.CONSTRUCTION: 2.5,
    IndicatorType.TESTING: 3.0,
    IndicatorType.TRANSPORT: 2.0,
    IndicatorType.PERSONNEL: 1.5,
    IndicatorType.EMISSIONS: 3.0,
    IndicatorType.FINANCIAL: 1.5,
}

# Dual-use materials watchlist (MTCR, CWC, BWC controlled items)
DUAL_USE_KEYWORDS = [
    "centrifuge", "maraging steel", "carbon fiber", "ring magnets",
    "tributyl phosphate", "fluorine", "uranium hexafluoride",
    "nerve agent precursor", "thiodiglycol", "phosphorus trichloride",
    "fermentation", "bioreactor", "autoclave", "lyophilizer",
    "guidance system", "gyroscope", "accelerometer", "propellant",
    "detonator", "shaped charge", "krytron", "spark gap",
    "yellowcake", "heavy water", "graphite block", "zirconium",
]

# High-risk proliferation countries (public IAEA/UNSC watchlists)
HIGH_RISK_COUNTRIES = [
    "North Korea", "Iran", "Syria", "Pakistan", "Libya",
]


@dataclass
class ProliferationIndicator:
    """A single I&W indicator observation."""
    indicator_type: IndicatorType
    facility_type: FacilityType
    description: str
    confidence: float  # 0.0 - 1.0
    severity: float    # 1-5
    country: str = ""
    facility_name: str = ""


@dataclass
class ProliferationAssessment:
    """Composite assessment for a facility or country."""
    total_score: float = 0.0
    threat_level: ThreatLevel = ThreatLevel.ROUTINE
    indicator_count: int = 0
    scores_by_type: dict[str, float] | None = None
    indicators: list[ProliferationIndicator] | None = None

    def __post_init__(self):
        if self.scores_by_type is None:
            self.scores_by_type = {}
        if self.indicators is None:
            self.indicators = []


def score_proliferation_indicators(
    indicators: list[dict[str, Any]],
) -> ProliferationAssessment:
    """Score a batch of proliferation indicators.

    Parameters
    ----------
    indicators:
        Each dict should contain:
        - indicator_type: one of IndicatorType values
        - facility_type: one of FacilityType values
        - severity: float 1-5
        - confidence: float 0.0-1.0
        - description: str
        - country: str (optional)
        - facility_name: str (optional)
    """
    assessment = ProliferationAssessment()
    type_totals: dict[str, float] = {}

    for ind_data in indicators:
        try:
            ind_type = IndicatorType(ind_data.get("indicator_type", ""))
        except ValueError:
            continue

        try:
            fac_type = FacilityType(ind_data.get("facility_type", ""))
        except ValueError:
            fac_type = FacilityType.DUAL_USE

        severity = float(ind_data.get("severity", 1))
        confidence = float(ind_data.get("confidence", 0.5))
        weight = INDICATOR_WEIGHTS.get(ind_type, 1.0)

        weighted_score = severity * weight * confidence

        indicator = ProliferationIndicator(
            indicator_type=ind_type,
            facility_type=fac_type,
            description=ind_data.get("description", ""),
            confidence=confidence,
            severity=severity,
            country=ind_data.get("country", ""),
            facility_name=ind_data.get("facility_name", ""),
        )
        assessment.indicators.append(indicator)
        assessment.indicator_count += 1

        type_totals[ind_type.value] = type_totals.get(ind_type.value, 0.0) + weighted_score

    assessment.scores_by_type = type_totals
    assessment.total_score = sum(type_totals.values())
    assessment.threat_level = classify_threat_level(assessment.total_score)
    return assessment


def classify_threat_level(score: float) -> ThreatLevel:
    """Map composite score to threat level."""
    if score >= 30:
        return ThreatLevel.IMMINENT
    if score >= 15:
        return ThreatLevel.HIGH
    if score >= 5:
        return ThreatLevel.ELEVATED
    return ThreatLevel.ROUTINE


def scan_for_dual_use(text: str) -> list[str]:
    """Scan text for dual-use material/technology keywords."""
    text_lower = text.lower()
    return [kw for kw in DUAL_USE_KEYWORDS if kw in text_lower]


def assess_country_risk(country: str, indicators: list[dict]) -> dict:
    """Assess proliferation risk for a specific country."""
    country_indicators = [i for i in indicators if i.get("country", "").lower() == country.lower()]
    assessment = score_proliferation_indicators(country_indicators)
    is_high_risk = country in HIGH_RISK_COUNTRIES

    return {
        "country": country,
        "high_risk_watchlist": is_high_risk,
        "total_score": assessment.total_score,
        "threat_level": assessment.threat_level.value,
        "indicator_count": assessment.indicator_count,
        "scores_by_type": assessment.scores_by_type,
    }
