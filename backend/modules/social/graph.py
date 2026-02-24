"""Social network influence mapping — graph construction and centrality.

Ported from social-network-influence-mapping-lab.  Builds a directed
graph from social-media posts with mention, reply, reshare, and "uses"
edges.  Computes degree and betweenness centrality to identify key
influencers and information brokers.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

try:
    import networkx as nx  # type: ignore[import-untyped]
except ImportError:
    nx = None


# ── edge types ────────────────────────────────────

class EdgeType:
    MENTION = "mention"
    REPLY = "reply"
    RESHARE = "reshare"
    USES = "uses"


ALL_EDGE_TYPES = frozenset({EdgeType.MENTION, EdgeType.REPLY, EdgeType.RESHARE, EdgeType.USES})


# ── data structures ───────────────────────────────

@dataclass
class InfluenceNode:
    """Centrality metrics for a single actor in the social graph."""
    actor_id: str
    degree_centrality: float = 0.0
    betweenness_centrality: float = 0.0
    in_degree: int = 0
    out_degree: int = 0
    edge_type_counts: dict[str, int] = field(default_factory=dict)


@dataclass
class GraphSummary:
    """High-level summary of the social graph."""
    node_count: int = 0
    edge_count: int = 0
    density: float = 0.0
    top_degree: list[InfluenceNode] = field(default_factory=list)
    top_betweenness: list[InfluenceNode] = field(default_factory=list)
    components: int = 0


# ── graph construction ────────────────────────────

def build_graph(
    posts: list[dict[str, Any]],
) -> "nx.DiGraph | None":
    """Build a directed social-influence graph from posts.

    Parameters
    ----------
    posts:
        Each dict must contain:
        - ``author`` : str — the posting actor
        - ``mentions`` : list[str] — actors mentioned (optional)
        - ``reply_to`` : str | None — actor being replied to (optional)
        - ``reshare_of`` : str | None — actor whose content is reshared (optional)
        - ``uses`` : list[str] — hashtags, tools, or channels used (optional)

    Returns
    -------
    networkx DiGraph with edge attribute ``rel_type`` indicating the
    relationship type.  Returns ``None`` if networkx is unavailable.
    """
    if nx is None:
        return None

    G = nx.DiGraph()

    for post in posts:
        author = post.get("author", "")
        if not author:
            continue

        # Ensure author node exists
        if not G.has_node(author):
            G.add_node(author, node_type="actor")

        # Mentions
        for mentioned in post.get("mentions", []):
            if mentioned and mentioned != author:
                if not G.has_node(mentioned):
                    G.add_node(mentioned, node_type="actor")
                _add_or_increment_edge(G, author, mentioned, EdgeType.MENTION)

        # Reply
        reply_to = post.get("reply_to")
        if reply_to and reply_to != author:
            if not G.has_node(reply_to):
                G.add_node(reply_to, node_type="actor")
            _add_or_increment_edge(G, author, reply_to, EdgeType.REPLY)

        # Reshare
        reshare_of = post.get("reshare_of")
        if reshare_of and reshare_of != author:
            if not G.has_node(reshare_of):
                G.add_node(reshare_of, node_type="actor")
            _add_or_increment_edge(G, author, reshare_of, EdgeType.RESHARE)

        # Uses (hashtags, channels, tools)
        for target in post.get("uses", []):
            if target:
                if not G.has_node(target):
                    G.add_node(target, node_type="resource")
                _add_or_increment_edge(G, author, target, EdgeType.USES)

    return G


def _add_or_increment_edge(
    G: "nx.DiGraph",
    src: str,
    dst: str,
    rel_type: str,
) -> None:
    """Add edge or increment weight if it already exists with the same type."""
    if G.has_edge(src, dst) and G[src][dst].get("rel_type") == rel_type:
        G[src][dst]["weight"] = G[src][dst].get("weight", 1) + 1
    else:
        # If edge exists with different type, store as multi-type
        if G.has_edge(src, dst):
            existing_types = G[src][dst].get("rel_types", set())
            if isinstance(existing_types, set):
                existing_types.add(rel_type)
            else:
                existing_types = {G[src][dst].get("rel_type", ""), rel_type}
            G[src][dst]["rel_types"] = existing_types
            G[src][dst]["weight"] = G[src][dst].get("weight", 1) + 1
        else:
            G.add_edge(src, dst, rel_type=rel_type, weight=1)


# ── centrality analysis ──────────────────────────

def compute_centrality(
    G: "nx.DiGraph",
    *,
    top_n: int = 10,
) -> GraphSummary:
    """Compute degree and betweenness centrality on the social graph.

    Parameters
    ----------
    G:
        Directed graph built by ``build_graph``.
    top_n:
        Number of top actors to include in the summary.

    Returns
    -------
    GraphSummary with overall metrics and ranked influence nodes.
    """
    if nx is None or G is None:
        return GraphSummary()

    degree_cent = nx.degree_centrality(G)
    betweenness_cent = nx.betweenness_centrality(G, weight="weight")

    # Build node details
    node_map: dict[str, InfluenceNode] = {}
    for node in G.nodes():
        # Count edge types
        edge_counts: dict[str, int] = defaultdict(int)
        for _, _, edata in G.out_edges(node, data=True):
            rt = edata.get("rel_type", "unknown")
            edge_counts[rt] += edata.get("weight", 1)
        for _, _, edata in G.in_edges(node, data=True):
            rt = edata.get("rel_type", "unknown")
            edge_counts[rt] += edata.get("weight", 1)

        node_map[node] = InfluenceNode(
            actor_id=node,
            degree_centrality=degree_cent.get(node, 0.0),
            betweenness_centrality=betweenness_cent.get(node, 0.0),
            in_degree=G.in_degree(node),
            out_degree=G.out_degree(node),
            edge_type_counts=dict(edge_counts),
        )

    # Rank
    by_degree = sorted(node_map.values(), key=lambda n: n.degree_centrality, reverse=True)
    by_betweenness = sorted(node_map.values(), key=lambda n: n.betweenness_centrality, reverse=True)

    # Component count (weakly connected for directed graphs)
    try:
        components = nx.number_weakly_connected_components(G)
    except Exception:
        components = 0

    return GraphSummary(
        node_count=G.number_of_nodes(),
        edge_count=G.number_of_edges(),
        density=nx.density(G),
        top_degree=by_degree[:top_n],
        top_betweenness=by_betweenness[:top_n],
        components=components,
    )


def build_and_analyse(
    posts: list[dict[str, Any]],
    *,
    top_n: int = 10,
) -> GraphSummary:
    """Convenience: build graph and compute centrality in one call."""
    G = build_graph(posts)
    if G is None:
        return GraphSummary()
    return compute_centrality(G, top_n=top_n)
