"""Disinformation narrative propagation graph builder.

Ported from disinformation-narrative-tracking-lab.  Groups social-media
posts by shared URL, then builds a directed graph showing how a narrative
propagates across platforms in chronological order.  The resulting
networkx DiGraph can be used for cascade analysis, origin detection,
and cross-platform amplification measurement.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

try:
    import networkx as nx  # type: ignore[import-untyped]
except ImportError:
    nx = None


# ── data structures ───────────────────────────────

@dataclass
class PropagationEdge:
    """A single propagation hop between two posts / platforms."""
    source_post_id: str
    target_post_id: str
    source_platform: str
    target_platform: str
    url: str
    time_delta_seconds: float


@dataclass
class PropagationResult:
    """Full propagation analysis result for a narrative / URL cluster."""
    url: str
    post_count: int = 0
    platform_count: int = 0
    edges: list[PropagationEdge] = field(default_factory=list)
    origin_platform: str = ""
    origin_post_id: str = ""
    cascade_depth: int = 0


# ── graph construction ────────────────────────────

def build_propagation_graph(
    posts: list[dict[str, Any]],
) -> "nx.DiGraph | None":
    """Build a directed propagation graph from social-media posts.

    Parameters
    ----------
    posts:
        Each dict must contain:
        - ``id``       : unique post identifier (str)
        - ``url``      : the URL being shared / discussed
        - ``platform`` : platform name (e.g. "twitter", "telegram")
        - ``timestamp``: ISO-8601 string or datetime

    Returns
    -------
    A networkx DiGraph where:
    - Nodes are post IDs with attributes ``platform``, ``timestamp``,
      ``url``.
    - Directed edges go from the *earlier* post to the *later* post
      sharing the same URL on a *different* platform, representing
      cross-platform propagation.

    Returns ``None`` if networkx is not installed.
    """
    if nx is None:
        return None

    G = nx.DiGraph()

    # Group posts by URL
    url_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for post in posts:
        url = post.get("url", "")
        if not url:
            continue
        url_groups[url].append(post)

    for url, group in url_groups.items():
        # Parse timestamps and sort chronologically
        parsed: list[tuple[datetime, dict[str, Any]]] = []
        for post in group:
            ts = post.get("timestamp")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except ValueError:
                    continue
            elif not isinstance(ts, datetime):
                continue
            parsed.append((ts, post))

        parsed.sort(key=lambda x: x[0])

        # Add nodes
        for ts, post in parsed:
            post_id = str(post.get("id", ""))
            G.add_node(
                post_id,
                platform=post.get("platform", ""),
                timestamp=ts.isoformat(),
                url=url,
            )

        # Create directed edges: earlier post -> later post (cross-platform)
        for i in range(len(parsed)):
            ts_i, post_i = parsed[i]
            platform_i = post_i.get("platform", "")
            id_i = str(post_i.get("id", ""))

            for j in range(i + 1, len(parsed)):
                ts_j, post_j = parsed[j]
                platform_j = post_j.get("platform", "")
                id_j = str(post_j.get("id", ""))

                # Only connect cross-platform propagation
                if platform_i == platform_j:
                    continue

                delta = (ts_j - ts_i).total_seconds()
                G.add_edge(
                    id_i,
                    id_j,
                    url=url,
                    time_delta_seconds=delta,
                    source_platform=platform_i,
                    target_platform=platform_j,
                )
                # Only connect to the *first* post on each new platform
                break

    return G


def analyse_propagation(
    posts: list[dict[str, Any]],
) -> list[PropagationResult]:
    """High-level propagation analysis grouped by URL.

    Returns one PropagationResult per unique URL, including cascade depth,
    origin platform, and the list of propagation edges.

    Works without networkx (returns edge-less results with counts only).
    """
    # Group by URL
    url_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for post in posts:
        url = post.get("url", "")
        if url:
            url_groups[url].append(post)

    results: list[PropagationResult] = []
    graph = build_propagation_graph(posts)

    for url, group in url_groups.items():
        platforms = {p.get("platform", "") for p in group}

        # Find earliest post (origin)
        earliest_ts: datetime | None = None
        origin_platform = ""
        origin_id = ""
        for post in group:
            ts = post.get("timestamp")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except ValueError:
                    continue
            elif not isinstance(ts, datetime):
                continue
            if earliest_ts is None or ts < earliest_ts:
                earliest_ts = ts
                origin_platform = post.get("platform", "")
                origin_id = str(post.get("id", ""))

        result = PropagationResult(
            url=url,
            post_count=len(group),
            platform_count=len(platforms),
            origin_platform=origin_platform,
            origin_post_id=origin_id,
        )

        # Extract edges from the graph
        if graph is not None:
            url_nodes = [
                n for n, d in graph.nodes(data=True)
                if d.get("url") == url
            ]
            subgraph = graph.subgraph(url_nodes)
            for src, dst, edata in subgraph.edges(data=True):
                result.edges.append(PropagationEdge(
                    source_post_id=src,
                    target_post_id=dst,
                    source_platform=edata.get("source_platform", ""),
                    target_platform=edata.get("target_platform", ""),
                    url=url,
                    time_delta_seconds=edata.get("time_delta_seconds", 0.0),
                ))

            # Cascade depth = longest path in the subgraph
            if len(url_nodes) > 0:
                try:
                    result.cascade_depth = nx.dag_longest_path_length(subgraph)
                except (nx.NetworkXError, nx.NetworkXUnfeasible):
                    result.cascade_depth = len(url_nodes) - 1

        results.append(result)

    results.sort(key=lambda r: r.post_count, reverse=True)
    return results
