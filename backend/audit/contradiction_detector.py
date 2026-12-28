"""
Contradiction Detection Engine for Temporal GraphRAG.

Identifies:
1. Cross-Engineer Conflicts (one engineer advocates for a technology while another argues against it).
2. Temporal Stance Reversals (same engineer argues against a technology earlier, then approves/commits later).
Evaluates whether subsequent PRs/sign-offs resolved the contradiction.
"""

from __future__ import annotations

from collections import defaultdict

from backend.graph.temporal_store import TemporalGraphStore


def detect_contradictions(graph_store: TemporalGraphStore) -> dict:
    """Scans temporal edges to uncover conflicting historical statements and stance reversals."""
    edges_by_tech: dict[str, list[dict]] = defaultdict(list)
    for edge in graph_store.edges:
        edges_by_tech[edge["target"]].append(edge)

    contradictions: list[dict] = []
    seen_pairs: set[tuple[str, str]] = set()

    for tech in sorted(edges_by_tech.keys()):
        tech_edges = sorted(edges_by_tech[tech], key=lambda e: (e["timestamp"], e["id"]))
        concerns = [e for e in tech_edges if e["relation"] == "ARGUED_AGAINST"]
        advocacies = [e for e in tech_edges if e["relation"] in ("ADVOCATED_FOR", "MIGRATED_TO")]
        resolutions = [
            e for e in tech_edges
            if e["relation"] in ("COMMITTED_CODE", "RESOLVED")
        ]

        # 1. Cross-engineer direct conflicts
        for con in concerns:
            for adv in advocacies:
                if con["source"] == adv["source"]:
                    continue
                pair_key = tuple(sorted((con["id"], adv["id"])))
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                subsequent_fixes = [
                    r for r in (resolutions + advocacies)
                    if r["timestamp"] > con["timestamp"]
                    and (r["source"] == con["source"] or r["relation"] in ("COMMITTED_CODE", "RESOLVED"))
                ]
                status = "resolved" if subsequent_fixes else "open_conflict"
                severity = "medium" if status == "resolved" else "high"

                contradictions.append(
                    {
                        "id": f"CONTRA-{len(contradictions) + 1:03d}",
                        "kind": "cross_engineer_conflict",
                        "technology": tech,
                        "severity": severity,
                        "status": status,
                        "summary": (
                            f"{adv['source']} advocated for {tech} ({adv['timestamp'][:10]}), "
                            f"while {con['source']} raised concerns ({con['timestamp'][:10]})."
                        ),
                        "statement_a": {
                            "author": adv["source"],
                            "relation": adv["relation"],
                            "timestamp": adv["timestamp"],
                            "source_id": adv["source_id"],
                            "quote": adv["quote"],
                        },
                        "statement_b": {
                            "author": con["source"],
                            "relation": con["relation"],
                            "timestamp": con["timestamp"],
                            "source_id": con["source_id"],
                            "quote": con["quote"],
                        },
                        "resolution_evidence": [
                            {
                                "author": fix["source"],
                                "relation": fix["relation"],
                                "timestamp": fix["timestamp"],
                                "source_id": fix["source_id"],
                                "quote": fix["quote"],
                            }
                            for fix in subsequent_fixes[:3]
                        ],
                    }
                )

        # 2. Temporal stance reversals by the same engineer
        for con in concerns:
            later_positive = [
                e for e in tech_edges
                if e["source"] == con["source"]
                and e["timestamp"] > con["timestamp"]
                and e["relation"] in ("ADVOCATED_FOR", "COMMITTED_CODE", "RESOLVED")
            ]
            for pos in later_positive:
                pair_key = tuple(sorted((con["id"], pos["id"])))
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                contradictions.append(
                    {
                        "id": f"CONTRA-{len(contradictions) + 1:03d}",
                        "kind": "temporal_stance_reversal",
                        "technology": tech,
                        "severity": "info",
                        "status": "resolved",
                        "summary": (
                            f"{con['source']} shifted stance on {tech} from {con['relation']} "
                            f"({con['timestamp'][:10]}) to {pos['relation']} ({pos['timestamp'][:10]})."
                        ),
                        "statement_a": {
                            "author": con["source"],
                            "relation": con["relation"],
                            "timestamp": con["timestamp"],
                            "source_id": con["source_id"],
                            "quote": con["quote"],
                        },
                        "statement_b": {
                            "author": pos["source"],
                            "relation": pos["relation"],
                            "timestamp": pos["timestamp"],
                            "source_id": pos["source_id"],
                            "quote": pos["quote"],
                        },
                        "resolution_evidence": [
                            {
                                "author": pos["source"],
                                "relation": pos["relation"],
                                "timestamp": pos["timestamp"],
                                "source_id": pos["source_id"],
                                "quote": pos["quote"],
                            }
                        ],
                    }
                )

    open_count = sum(1 for c in contradictions if c["status"] == "open_conflict")
    resolved_count = sum(1 for c in contradictions if c["status"] == "resolved")
    return {
        "total_contradictions": len(contradictions),
        "open_conflicts": open_count,
        "resolved_conflicts": resolved_count,
        "contradictions": contradictions,
    }
