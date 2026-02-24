"""Cryptocurrency wallet risk scoring.

Ported from dark-web-crypto-monitoring-lab.  Computes a composite risk
score for a wallet address based on:

- **context_count** : number of distinct dark-web / forum contexts
  where the address appears (weight 1.5)
- **tx_count** : total on-chain transactions associated with the
  address (weight 1.0)
- **volume** : normalised transaction volume, typically a log-scale
  indicator (weight 2.0)

Risk tiers:
  High   >= 6.0
  Medium >= 3.0
  Low    <  3.0
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CryptoRiskTier(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ── weights ───────────────────────────────────────

WEIGHT_CONTEXT: float = 1.5
WEIGHT_TX_COUNT: float = 1.0
WEIGHT_VOLUME: float = 2.0

THRESHOLD_HIGH: float = 6.0
THRESHOLD_MEDIUM: float = 3.0


# ── data structures ───────────────────────────────

@dataclass
class WalletRiskScore:
    """Risk assessment result for a single wallet address."""
    address: str
    score: float
    tier: CryptoRiskTier
    context_count: int = 0
    tx_count: int = 0
    volume: float = 0.0
    breakdown: dict[str, float] = field(default_factory=dict)


# ── scoring ───────────────────────────────────────

def classify_tier(score: float) -> CryptoRiskTier:
    """Map raw score to risk tier."""
    if score >= THRESHOLD_HIGH:
        return CryptoRiskTier.HIGH
    if score >= THRESHOLD_MEDIUM:
        return CryptoRiskTier.MEDIUM
    return CryptoRiskTier.LOW


def score_wallet(
    address: str,
    *,
    context_count: int = 0,
    tx_count: int = 0,
    volume: float = 0.0,
) -> WalletRiskScore:
    """Compute risk score for a single wallet.

    Parameters
    ----------
    address:
        The cryptocurrency address being scored.
    context_count:
        Number of distinct contexts (pages, posts, forums) where the
        address was observed.
    tx_count:
        Number of on-chain transactions.
    volume:
        Normalised transaction volume indicator (e.g. log10(total_usd)).

    Returns
    -------
    WalletRiskScore with composite score and tier.
    """
    ctx_component = context_count * WEIGHT_CONTEXT
    tx_component = tx_count * WEIGHT_TX_COUNT
    vol_component = volume * WEIGHT_VOLUME

    total = ctx_component + tx_component + vol_component

    return WalletRiskScore(
        address=address,
        score=round(total, 4),
        tier=classify_tier(total),
        context_count=context_count,
        tx_count=tx_count,
        volume=volume,
        breakdown={
            "context": round(ctx_component, 4),
            "tx_count": round(tx_component, 4),
            "volume": round(vol_component, 4),
        },
    )


def score_wallets_batch(
    wallets: list[dict[str, Any]],
) -> list[WalletRiskScore]:
    """Score multiple wallets from a list of dicts.

    Each dict must contain ``address`` (str) and optionally
    ``context_count`` (int), ``tx_count`` (int), ``volume`` (float).

    Returns
    -------
    List of WalletRiskScore sorted by score descending.
    """
    results: list[WalletRiskScore] = []
    for w in wallets:
        results.append(score_wallet(
            address=w.get("address", ""),
            context_count=int(w.get("context_count", 0)),
            tx_count=int(w.get("tx_count", 0)),
            volume=float(w.get("volume", 0.0)),
        ))
    results.sort(key=lambda r: r.score, reverse=True)
    return results


def filter_by_tier(
    scores: list[WalletRiskScore],
    tier: CryptoRiskTier,
) -> list[WalletRiskScore]:
    """Return only scores matching the requested tier."""
    return [s for s in scores if s.tier == tier]
