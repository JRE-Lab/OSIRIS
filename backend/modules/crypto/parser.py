"""Cryptocurrency address extraction from unstructured text.

Ported from dark-web-crypto-monitoring-lab.  Provides regex-based
extraction of BTC (legacy + bech32) and ETH addresses from arbitrary
text content such as dark-web scrapes, forum posts, or paste sites.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CryptoNetwork(str, Enum):
    BTC = "BTC"
    ETH = "ETH"


@dataclass(frozen=True)
class ExtractedAddress:
    """A cryptocurrency address extracted from text."""
    address: str
    network: CryptoNetwork
    start: int            # character offset in source text
    end: int
    context: str = ""     # surrounding text snippet for analyst review


# ── regex patterns ────────────────────────────────

# BTC bech32 (bc1…) — 25-39 lower-case alphanumeric after prefix
_BTC_BECH32 = re.compile(r"\bbc1[0-9a-z]{25,39}\b")

# BTC legacy (P2PKH starts with 1, P2SH starts with 3)
# Base58Check charset: excludes 0, O, I, l
_BTC_LEGACY = re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b")

# ETH — 0x followed by exactly 40 hex characters
_ETH = re.compile(r"\b0x[a-fA-F0-9]{40}\b")

# Combined pattern order: bech32 first (more specific), then legacy, then ETH
_PATTERNS: list[tuple[re.Pattern[str], CryptoNetwork]] = [
    (_BTC_BECH32, CryptoNetwork.BTC),
    (_BTC_LEGACY, CryptoNetwork.BTC),
    (_ETH, CryptoNetwork.ETH),
]

# Context window: characters before/after the address to capture
_CONTEXT_WINDOW: int = 60


# ── extraction ────────────────────────────────────

def extract_addresses(text: str, *, context_window: int = _CONTEXT_WINDOW) -> list[ExtractedAddress]:
    """Extract all cryptocurrency addresses from *text*.

    Parameters
    ----------
    text:
        Raw text to scan (HTML should be stripped beforehand).
    context_window:
        Number of characters of surrounding text to include in each
        result for analyst review.

    Returns
    -------
    Deduplicated list of ExtractedAddress, ordered by position in text.
    """
    seen: set[str] = set()
    results: list[ExtractedAddress] = []

    for pattern, network in _PATTERNS:
        for match in pattern.finditer(text):
            addr = match.group()
            if addr in seen:
                continue
            seen.add(addr)

            # Grab surrounding context
            ctx_start = max(0, match.start() - context_window)
            ctx_end = min(len(text), match.end() + context_window)
            context = text[ctx_start:ctx_end].replace("\n", " ").strip()

            results.append(ExtractedAddress(
                address=addr,
                network=network,
                start=match.start(),
                end=match.end(),
                context=context,
            ))

    # Sort by position in text
    results.sort(key=lambda a: a.start)
    return results


def extract_by_network(
    text: str,
    network: CryptoNetwork,
) -> list[ExtractedAddress]:
    """Extract addresses for a specific network only."""
    return [a for a in extract_addresses(text) if a.network == network]


def extract_addresses_bulk(
    documents: list[dict[str, Any]],
    *,
    text_field: str = "content",
    id_field: str = "id",
) -> dict[str, list[ExtractedAddress]]:
    """Extract addresses from multiple documents.

    Parameters
    ----------
    documents:
        Each dict must contain *text_field* (str) and optionally *id_field*.

    Returns
    -------
    Mapping from document id to list of extracted addresses.
    """
    results: dict[str, list[ExtractedAddress]] = {}
    for doc in documents:
        doc_id = str(doc.get(id_field, ""))
        text = doc.get(text_field, "")
        if text:
            results[doc_id] = extract_addresses(text)
    return results
