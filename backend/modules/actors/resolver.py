"""Entity resolution — fuzzy name matching, alias tracking, merge suggestions.

Provides a lightweight, in-process entity resolution engine for OSIRIS.
Entities (people, organisations, vessels, wallets, etc.) are tracked with
canonical names, alias sets, and metadata.  The resolver uses
Levenshtein-style similarity (via ``difflib``) to find fuzzy matches and
proposes merge candidates when two entities look like duplicates.
"""

from __future__ import annotations

import difflib
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ── data structures ───────────────────────────────

@dataclass
class ResolvedEntity:
    """An entity with canonical identity and known aliases."""
    entity_id: str
    canonical_name: str
    entity_type: str           # person | org | wallet | vessel | frequency | ip | country
    aliases: set[str] = field(default_factory=set)
    metadata: dict[str, Any] = field(default_factory=dict)
    first_seen: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_modules: set[str] = field(default_factory=set)


@dataclass
class MergeSuggestion:
    """A proposed merge of two entities believed to be the same."""
    entity_a_id: str
    entity_b_id: str
    entity_a_name: str
    entity_b_name: str
    similarity: float          # 0.0 - 1.0
    reason: str
    auto_merge: bool = False   # True if similarity >= auto-merge threshold


@dataclass
class MatchResult:
    """Result of searching for an entity by name."""
    entity: ResolvedEntity
    similarity: float
    matched_on: str  # "canonical" | "alias"


# ── normalisation ─────────────────────────────────

_WHITESPACE_RE = re.compile(r"\s+")


def normalise_name(name: str) -> str:
    """Normalise a name for comparison: lowercase, collapse whitespace, strip."""
    return _WHITESPACE_RE.sub(" ", name.strip().lower())


# ── resolver engine ───────────────────────────────

class EntityResolver:
    """In-memory entity resolution engine.

    Tracks entities, their aliases, and proposes merges when fuzzy
    matching finds near-duplicates.
    """

    def __init__(
        self,
        *,
        match_threshold: float = 0.80,
        auto_merge_threshold: float = 0.95,
    ) -> None:
        """
        Parameters
        ----------
        match_threshold:
            Minimum similarity (0-1) to consider a name a potential
            match when searching.
        auto_merge_threshold:
            Similarity at or above which a merge suggestion is flagged
            for automatic (unattended) merge.
        """
        self.match_threshold = match_threshold
        self.auto_merge_threshold = auto_merge_threshold
        self._entities: dict[str, ResolvedEntity] = {}
        # Index: normalised name -> entity_id  (covers canonical + aliases)
        self._name_index: dict[str, str] = {}

    # ── CRUD ──────────────────────────────────────

    def add_entity(
        self,
        name: str,
        entity_type: str,
        *,
        aliases: set[str] | None = None,
        metadata: dict[str, Any] | None = None,
        source_module: str = "",
    ) -> ResolvedEntity:
        """Register a new entity.  Returns the created entity."""
        entity_id = uuid.uuid4().hex[:12]
        norm = normalise_name(name)

        entity = ResolvedEntity(
            entity_id=entity_id,
            canonical_name=name,
            entity_type=entity_type,
            aliases=aliases or set(),
            metadata=metadata or {},
            source_modules={source_module} if source_module else set(),
        )

        self._entities[entity_id] = entity
        self._name_index[norm] = entity_id

        for alias in entity.aliases:
            self._name_index[normalise_name(alias)] = entity_id

        return entity

    def get_entity(self, entity_id: str) -> ResolvedEntity | None:
        return self._entities.get(entity_id)

    def add_alias(self, entity_id: str, alias: str) -> bool:
        """Add an alias to an existing entity.  Returns True on success."""
        entity = self._entities.get(entity_id)
        if entity is None:
            return False

        norm = normalise_name(alias)
        entity.aliases.add(alias)
        self._name_index[norm] = entity_id
        entity.last_seen = datetime.now(timezone.utc)
        return True

    def remove_entity(self, entity_id: str) -> bool:
        entity = self._entities.pop(entity_id, None)
        if entity is None:
            return False

        # Clean up name index
        norm_canonical = normalise_name(entity.canonical_name)
        self._name_index.pop(norm_canonical, None)
        for alias in entity.aliases:
            self._name_index.pop(normalise_name(alias), None)
        return True

    # ── searching ─────────────────────────────────

    def resolve(self, name: str) -> ResolvedEntity | None:
        """Exact resolve: return entity if name matches canonical or alias."""
        norm = normalise_name(name)
        eid = self._name_index.get(norm)
        if eid:
            entity = self._entities[eid]
            entity.last_seen = datetime.now(timezone.utc)
            return entity
        return None

    def fuzzy_search(
        self,
        name: str,
        *,
        top_n: int = 5,
        threshold: float | None = None,
    ) -> list[MatchResult]:
        """Find entities whose name or alias fuzzy-matches *name*.

        Uses ``difflib.SequenceMatcher`` ratio for similarity scoring.
        """
        threshold = threshold if threshold is not None else self.match_threshold
        query_norm = normalise_name(name)
        results: list[MatchResult] = []
        seen_ids: set[str] = set()

        for indexed_name, eid in self._name_index.items():
            if eid in seen_ids:
                continue

            ratio = difflib.SequenceMatcher(None, query_norm, indexed_name).ratio()
            if ratio >= threshold:
                entity = self._entities[eid]
                matched_on = (
                    "canonical"
                    if indexed_name == normalise_name(entity.canonical_name)
                    else "alias"
                )
                results.append(MatchResult(
                    entity=entity,
                    similarity=round(ratio, 4),
                    matched_on=matched_on,
                ))
                seen_ids.add(eid)

        results.sort(key=lambda r: r.similarity, reverse=True)
        return results[:top_n]

    # ── merge suggestions ─────────────────────────

    def suggest_merges(self) -> list[MergeSuggestion]:
        """Scan all entities for potential duplicates.

        Compares every pair of entities (O(n^2) — intended for moderate
        entity counts; for large datasets use blocking strategies).
        """
        suggestions: list[MergeSuggestion] = []
        entities = list(self._entities.values())
        seen_pairs: set[tuple[str, str]] = set()

        for i in range(len(entities)):
            for j in range(i + 1, len(entities)):
                a = entities[i]
                b = entities[j]

                # Only compare same-type entities
                if a.entity_type != b.entity_type:
                    continue

                pair_key = tuple(sorted([a.entity_id, b.entity_id]))
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                # Compare all name variants
                best_sim = 0.0
                a_names = {normalise_name(a.canonical_name)} | {normalise_name(al) for al in a.aliases}
                b_names = {normalise_name(b.canonical_name)} | {normalise_name(al) for al in b.aliases}

                for an in a_names:
                    for bn in b_names:
                        sim = difflib.SequenceMatcher(None, an, bn).ratio()
                        if sim > best_sim:
                            best_sim = sim

                if best_sim >= self.match_threshold:
                    suggestions.append(MergeSuggestion(
                        entity_a_id=a.entity_id,
                        entity_b_id=b.entity_id,
                        entity_a_name=a.canonical_name,
                        entity_b_name=b.canonical_name,
                        similarity=round(best_sim, 4),
                        reason=f"Name similarity {best_sim:.0%}",
                        auto_merge=best_sim >= self.auto_merge_threshold,
                    ))

        suggestions.sort(key=lambda s: s.similarity, reverse=True)
        return suggestions

    def merge_entities(
        self,
        keep_id: str,
        merge_id: str,
    ) -> ResolvedEntity | None:
        """Merge entity *merge_id* into *keep_id*.

        The kept entity inherits all aliases, metadata, and source
        modules from the merged entity.  The merged entity is removed.
        """
        keep = self._entities.get(keep_id)
        merge = self._entities.get(merge_id)
        if keep is None or merge is None:
            return None

        # Transfer aliases (including merged entity's canonical name)
        keep.aliases.add(merge.canonical_name)
        keep.aliases |= merge.aliases
        keep.aliases.discard(keep.canonical_name)  # don't alias self

        # Merge metadata (keep wins on conflicts)
        for k, v in merge.metadata.items():
            if k not in keep.metadata:
                keep.metadata[k] = v

        # Merge source modules
        keep.source_modules |= merge.source_modules

        # Update timestamps
        if merge.first_seen < keep.first_seen:
            keep.first_seen = merge.first_seen
        keep.last_seen = datetime.now(timezone.utc)

        # Remove merged entity and re-index
        self.remove_entity(merge_id)

        # Re-index kept entity aliases
        for alias in keep.aliases:
            self._name_index[normalise_name(alias)] = keep_id

        return keep

    # ── introspection ─────────────────────────────

    @property
    def entity_count(self) -> int:
        return len(self._entities)

    def all_entities(self) -> list[ResolvedEntity]:
        return list(self._entities.values())

    def entities_by_type(self, entity_type: str) -> list[ResolvedEntity]:
        return [e for e in self._entities.values() if e.entity_type == entity_type]
