"""
Decision Evolution Tracker Engine.

Clusters graph edges into chronological decision lifecycles:
Proposal -> Supporting Arguments -> Opposing Arguments -> Implementation -> Final Outcome.
Computes lifecycles dynamically from graph topology & record timestamps.
"""

from __future__ import annotations

from collections import defaultdict

from backend.graph.temporal_store import TemporalGraphStore


def _connected_technology_components(edges: list[dict]) -> list[set[str]]:
    """Groups technologies that co-occur in the same source events into decision domains."""
    event_to_techs: dict[str, set[str]] = defaultdict(set)
    adj: dict[str, set[str]] = defaultdict(set)

    for e in edges:
        if e["target_type"] == "Technology":
            event_to_techs[e["source_id"]].add(e["target"])
            adj.setdefault(e["target"], set())

    for techs in event_to_techs.values():
        tech_list = list(techs)
        for t in tech_list:
            for other in tech_list:
                if t != other:
                    adj[t].add(other)

    visited: set[str] = set()
    components: list[set[str]] = []
    for node in sorted(adj.keys()):
        if node in visited:
            continue
        stack = [node]
        comp: set[str] = set()
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            comp.add(cur)
            stack.extend(adj[cur] - visited)
        components.append(comp)
    return components


def _classify_outcome(component_edges: list[dict]) -> tuple[str, str]:
    relations = {e["relation"] for e in component_edges}
    has_migration = "MIGRATED_TO" in relations
    has_commits = "COMMITTED_CODE" in relations
    has_resolved = "RESOLVED" in relations
    concerns = [e for e in component_edges if e["relation"] == "ARGUED_AGAINST"]
    later_signoffs = [
        e for e in component_edges
        if e["relation"] in ("ADVOCATED_FOR", "COMMITTED_CODE", "RESOLVED", "MIGRATED_TO")
        and (not concerns or e["timestamp"] > concerns[-1]["timestamp"])
    ]

    if has_migration and (has_commits or has_resolved):
        return "Completed & Migrated", "Production cutover implemented after resolving engineering blockers."
    if has_commits and has_resolved:
        if concerns and not later_signoffs:
            return "Partially Implemented (Open Concerns)", "Code committed, though latest engineering concerns remain open."
        return "Adopted & Implemented", "Engineering concerns addressed and solution merged/resolved."
    if has_commits or has_resolved:
        return "In Implementation", "Active commits or resolved tickets recorded for this initiative."
    if concerns:
        return "Debated / Blocked", "Concerns raised with no merged resolution yet."
    return "Proposed", "Initial architectural advocacy recorded."


def build_decision_evolutions(graph_store: TemporalGraphStore, records: list[dict]) -> list[dict]:
    """Constructs structured chronological decision lifecycles across technologies."""
    components = _connected_technology_components(graph_store.edges)
    records_by_id = {r["id"]: r for r in records}
    decisions: list[dict] = []

    for idx, tech_set in enumerate(components):
        comp_edges = [e for e in graph_store.edges if e["target"] in tech_set]
        comp_edges.sort(key=lambda e: (e["timestamp"], e["id"]))
        if not comp_edges:
            continue

        # Deduplicate per (source_id, source, relation, target) for clean narrative steps
        def to_entry(edge: dict) -> dict:
            rec = records_by_id.get(edge["source_id"], {})
            return {
                "edge_id": edge["id"],
                "source_id": edge["source_id"],
                "source_kind": edge["source_kind"],
                "author": edge["source"],
                "technology": edge["target"],
                "relation": edge["relation"],
                "timestamp": edge["timestamp"],
                "location": rec.get("location", ""),
                "quote": edge["quote"],
                "data_origin": edge.get("data_origin", "demo"),
            }

        advocacy_edges = [e for e in comp_edges if e["relation"] in ("ADVOCATED_FOR", "MIGRATED_TO")]
        proposals = [to_entry(advocacy_edges[0])] if advocacy_edges else [to_entry(comp_edges[0])]
        proposal_ids = {p["edge_id"] for p in proposals}

        supporting = [to_entry(e) for e in advocacy_edges if e["id"] not in proposal_ids]
        opposing = [to_entry(e) for e in comp_edges if e["relation"] == "ARGUED_AGAINST"]
        executions = [to_entry(e) for e in comp_edges if e["relation"] in ("COMMITTED_CODE", "RESOLVED")]

        outcome_status, outcome_summary = _classify_outcome(comp_edges)
        sorted_techs = sorted(tech_set)
        title = " / ".join(sorted_techs[:4]) + ("..." if len(sorted_techs) > 4 else "")

        decisions.append(
            {
                "decision_id": f"DEC-{idx + 1:02d}",
                "title": title,
                "technologies": sorted_techs,
                "participants": sorted({e["source"] for e in comp_edges if e["source_type"] == "Engineer"}),
                "started_at": comp_edges[0]["timestamp"],
                "last_updated": comp_edges[-1]["timestamp"],
                "outcome_status": outcome_status,
                "outcome_summary": outcome_summary,
                "stages": {
                    "proposals": proposals,
                    "supporting_arguments": supporting,
                    "opposing_arguments": opposing,
                    "executions": executions,
                },
                "event_count": len(comp_edges),
            }
        )

    decisions.sort(key=lambda d: d["started_at"])
    return decisions
