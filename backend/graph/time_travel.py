"""
Time Travel Snapshot & Diff Engine (ChronoGraph Intelligence Engine).

Computes exact cumulative graph snapshots at Date A and Date B,
returning added/removed nodes, edges, and temporal stance shifts.
"""

from __future__ import annotations

from backend.graph.temporal_store import TemporalGraphStore


def _snapshot_until(graph_store: TemporalGraphStore, cutoff_date: str) -> dict:
    edges = [e for e in graph_store.edges if e["timestamp"][:10] <= cutoff_date]
    node_ids = {e["source"] for e in edges} | {e["target"] for e in edges}
    nodes = [graph_store.nodes[nid] for nid in sorted(node_ids) if nid in graph_store.nodes]
    return {
        "cutoff_date": cutoff_date,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def compare_snapshots(
    graph_store: TemporalGraphStore,
    date_a: str,
    date_b: str,
) -> dict:
    """Compares the temporal knowledge graph state between two historical dates."""
    snap_a = _snapshot_until(graph_store, date_a)
    snap_b = _snapshot_until(graph_store, date_b)

    nodes_a = {n["id"] for n in snap_a["nodes"]}
    nodes_b = {n["id"] for n in snap_b["nodes"]}
    edges_a = {e["id"]: e for e in snap_a["edges"]}
    edges_b = {e["id"]: e for e in snap_b["edges"]}

    added_node_ids = sorted(nodes_b - nodes_a)
    removed_node_ids = sorted(nodes_a - nodes_b)
    added_edges = [edges_b[eid] for eid in sorted(edges_b.keys() - edges_a.keys())]
    removed_edges = [edges_a[eid] for eid in sorted(edges_a.keys() - edges_b.keys())]

    added_edges.sort(key=lambda e: (e["timestamp"], e["id"]))
    removed_edges.sort(key=lambda e: (e["timestamp"], e["id"]))

    # Detect stance shifts on shared (source, target) or target entities between snapshots
    earlier_relations: dict[tuple[str, str], list[dict]] = {}
    for e in snap_a["edges"]:
        earlier_relations.setdefault((e["source"], e["target"]), []).append(e)

    stance_shifts: list[dict] = []
    for e in added_edges:
        prior = earlier_relations.get((e["source"], e["target"]), [])
        for prev in prior:
            if prev["relation"] != e["relation"]:
                stance_shifts.append(
                    {
                        "engineer_or_entity": e["source"],
                        "technology": e["target"],
                        "from_relation": prev["relation"],
                        "from_date": prev["timestamp"][:10],
                        "from_source_id": prev["source_id"],
                        "to_relation": e["relation"],
                        "to_date": e["timestamp"][:10],
                        "to_source_id": e["source_id"],
                        "evidence_quote": e["quote"],
                    }
                )

    available_dates = sorted({e["timestamp"][:10] for e in graph_store.edges})
    return {
        "date_a": date_a,
        "date_b": date_b,
        "available_dates": available_dates,
        "snapshot_a": snap_a,
        "snapshot_b": snap_b,
        "diff": {
            "added_nodes": [graph_store.nodes[nid] for nid in added_node_ids],
            "removed_nodes": [graph_store.nodes[nid] for nid in removed_node_ids],
            "added_edges": added_edges,
            "removed_edges": removed_edges,
            "stance_shifts": stance_shifts,
            "delta_nodes": len(added_node_ids) - len(removed_node_ids),
            "delta_edges": len(added_edges) - len(removed_edges),
        },
        "cypher_comparison": (
            f"MATCH (s)-[r]->(t) WHERE r.timestamp > '{date_a}T23:59:59Z' "
            f"AND r.timestamp <= '{date_b}T23:59:59Z' "
            "RETURN s.name, type(r), t.name, r.timestamp ORDER BY r.timestamp ASC"
        ),
    }
