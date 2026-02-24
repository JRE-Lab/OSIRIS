"""Financial intelligence — suspicious transaction detection algorithms.

Ported from finint-suspicious-transactions-analysis-lab.  Implements three
detection algorithms that operate on lists of transaction dicts:

1. **Structuring** — multiple transactions on the same day, each below the
   reporting threshold ($10 000), whose sum meets or exceeds $25 000.
2. **High-risk jurisdiction** — any party located in a sanctioned /
   high-risk jurisdiction.
3. **Round-tripping** — cycle detection in the transaction graph where
   funds return to the originator (requires networkx).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

try:
    import networkx as nx  # type: ignore[import-untyped]
except ImportError:
    nx = None  # graceful degradation — round-tripping disabled


# ── configuration constants ───────────────────────

STRUCTURING_MIN_TXS: int = 3
STRUCTURING_INDIVIDUAL_CAP: float = 10_000.0
STRUCTURING_SUM_THRESHOLD: float = 25_000.0
STRUCTURING_RISK_SCORE: float = 30.0

HIGH_RISK_JURISDICTIONS: frozenset[str] = frozenset({
    "RU", "IR", "KP", "SY", "CU", "VE", "MM", "BY",
})
JURISDICTION_RISK_SCORE: float = 25.0

ROUND_TRIP_RISK_SCORE: float = 40.0


# ── data structures ───────────────────────────────

@dataclass
class DetectionAlert:
    """An alert emitted by a detection algorithm."""
    algorithm: str
    risk_score: float
    description: str
    transactions: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


# ── detection algorithms ──────────────────────────

def detect_structuring(transactions: list[dict[str, Any]]) -> list[DetectionAlert]:
    """Detect potential structuring (smurfing).

    Groups transactions by (sender, date).  Flags groups where:
    - There are >= ``STRUCTURING_MIN_TXS`` transactions in one day,
    - Every individual amount is below ``STRUCTURING_INDIVIDUAL_CAP``, AND
    - The sum of amounts >= ``STRUCTURING_SUM_THRESHOLD``.

    Each transaction dict must contain ``sender`` (str), ``amount`` (float),
    and ``date`` (str ``YYYY-MM-DD`` or ``datetime``).
    """
    alerts: list[DetectionAlert] = []

    # Group by (sender, date)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for tx in transactions:
        sender = tx.get("sender", "")
        raw_date = tx.get("date", "")
        if isinstance(raw_date, datetime):
            day = raw_date.strftime("%Y-%m-%d")
        else:
            day = str(raw_date)[:10]
        groups[(sender, day)].append(tx)

    for (sender, day), txs in groups.items():
        if len(txs) < STRUCTURING_MIN_TXS:
            continue

        amounts = [float(t.get("amount", 0)) for t in txs]

        if not all(a < STRUCTURING_INDIVIDUAL_CAP for a in amounts):
            continue

        total = sum(amounts)
        if total < STRUCTURING_SUM_THRESHOLD:
            continue

        alerts.append(DetectionAlert(
            algorithm="structuring",
            risk_score=STRUCTURING_RISK_SCORE,
            description=(
                f"Potential structuring by {sender} on {day}: "
                f"{len(txs)} transactions totalling ${total:,.2f}, "
                f"each below ${STRUCTURING_INDIVIDUAL_CAP:,.0f} reporting threshold."
            ),
            transactions=txs,
            metadata={"sender": sender, "date": day, "total": total, "count": len(txs)},
        ))

    return alerts


def detect_high_risk_jurisdiction(
    transactions: list[dict[str, Any]],
    *,
    extra_jurisdictions: set[str] | None = None,
) -> list[DetectionAlert]:
    """Flag transactions involving high-risk / sanctioned jurisdictions.

    Each transaction dict should contain ``sender_country`` and/or
    ``receiver_country`` as ISO-3166-1 alpha-2 codes (e.g. ``"RU"``).
    """
    alerts: list[DetectionAlert] = []
    jurisdictions = HIGH_RISK_JURISDICTIONS | (extra_jurisdictions or set())

    for tx in transactions:
        flagged_parties: list[str] = []
        sender_country = tx.get("sender_country", "").upper()
        receiver_country = tx.get("receiver_country", "").upper()

        if sender_country in jurisdictions:
            flagged_parties.append(f"sender ({sender_country})")
        if receiver_country in jurisdictions:
            flagged_parties.append(f"receiver ({receiver_country})")

        if flagged_parties:
            alerts.append(DetectionAlert(
                algorithm="high_risk_jurisdiction",
                risk_score=JURISDICTION_RISK_SCORE,
                description=(
                    f"Transaction involves high-risk jurisdiction: "
                    f"{', '.join(flagged_parties)}. "
                    f"Amount: ${float(tx.get('amount', 0)):,.2f}."
                ),
                transactions=[tx],
                metadata={
                    "flagged_parties": flagged_parties,
                    "sender_country": sender_country,
                    "receiver_country": receiver_country,
                },
            ))

    return alerts


def detect_round_tripping(transactions: list[dict[str, Any]]) -> list[DetectionAlert]:
    """Detect round-tripping via cycle detection in the transaction graph.

    Builds a directed graph from sender -> receiver.  Uses networkx to
    find simple cycles, indicating funds that return to the originator.

    Each transaction dict must contain ``sender`` and ``receiver`` (str).
    """
    if nx is None:
        return []

    alerts: list[DetectionAlert] = []

    # Build directed multigraph
    G = nx.DiGraph()
    edge_txs: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for tx in transactions:
        sender = tx.get("sender", "")
        receiver = tx.get("receiver", "")
        if not sender or not receiver or sender == receiver:
            continue
        amount = float(tx.get("amount", 0))
        G.add_edge(sender, receiver, amount=amount)
        edge_txs[(sender, receiver)].append(tx)

    # Find simple cycles
    try:
        cycles = list(nx.simple_cycles(G))
    except Exception:
        return alerts

    for cycle in cycles:
        if len(cycle) < 2:
            continue

        # Gather all transactions in the cycle
        cycle_txs: list[dict[str, Any]] = []
        total_amount = 0.0
        for i in range(len(cycle)):
            src = cycle[i]
            dst = cycle[(i + 1) % len(cycle)]
            cycle_txs.extend(edge_txs.get((src, dst), []))
            for t in edge_txs.get((src, dst), []):
                total_amount += float(t.get("amount", 0))

        path_str = " -> ".join(cycle) + f" -> {cycle[0]}"

        alerts.append(DetectionAlert(
            algorithm="round_tripping",
            risk_score=ROUND_TRIP_RISK_SCORE,
            description=(
                f"Potential round-tripping detected: {path_str}. "
                f"{len(cycle_txs)} transactions, total ${total_amount:,.2f}."
            ),
            transactions=cycle_txs,
            metadata={
                "cycle": cycle,
                "path": path_str,
                "total_amount": total_amount,
                "hop_count": len(cycle),
            },
        ))

    return alerts


# ── unified entry point ──────────────────────────

def run_all_detections(
    transactions: list[dict[str, Any]],
    *,
    extra_jurisdictions: set[str] | None = None,
) -> list[DetectionAlert]:
    """Run all three detection algorithms and return combined alerts.

    Parameters
    ----------
    transactions:
        List of transaction dicts.  Each should contain at minimum:
        ``sender``, ``receiver``, ``amount``, ``date``,
        ``sender_country``, ``receiver_country``.

    Returns
    -------
    Flat list of DetectionAlert across all algorithms, sorted by
    risk_score descending.
    """
    alerts: list[DetectionAlert] = []
    alerts.extend(detect_structuring(transactions))
    alerts.extend(detect_high_risk_jurisdiction(
        transactions, extra_jurisdictions=extra_jurisdictions,
    ))
    alerts.extend(detect_round_tripping(transactions))
    alerts.sort(key=lambda a: a.risk_score, reverse=True)
    return alerts
