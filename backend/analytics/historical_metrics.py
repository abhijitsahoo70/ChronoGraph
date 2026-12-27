"""
Historical Analytics Engine.

Computes temporal engineering velocity, source distribution (Slack vs GitHub PR vs Jira),
engineer graph centrality, and technology contention metrics directly from ingested data.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from backend.graph.temporal_store import TemporalGraphStore


def compute_historical_analytics(records: list[dict], graph_store: TemporalGraphStore) -> dict:
    """Builds chart-ready historical analytics from real ingested records and graph edges."""
    source_counts = Counter(r.get("source_kind", "unknown") for r in records)
    origin_counts = Counter(r.get("data_origin", "demo") for r in records)

    monthly_map: dict[str, dict] = defaultdict(
        lambda: {"month": "", "slack": 0, "github_pr": 0, "jira": 0, "custom": 0, "edges": 0, "concerns": 0}
    )
    for rec in records:
        ym = str(rec.get("timestamp", ""))[:7]
        if not ym:
            continue
        bucket = monthly_map[ym]
        bucket["month"] = ym
        kind = rec.get("source_kind", "custom")
        if kind in bucket:
            bucket[kind] += 1

    for edge in graph_store.edges:
        ym = edge["month"]
        bucket = monthly_map[ym]
        bucket["month"] = ym
        bucket["edges"] += 1
        if edge["relation"] == "ARGUED_AGAINST":
            bucket["concerns"] += 1

    monthly_velocity = [monthly_map[m] for m in sorted(monthly_map.keys())]

    eng_stats: dict[str, dict] = defaultdict(
        lambda: {"engineer": "", "total_edges": 0, "advocated": 0, "concerns": 0, "commits": 0, "resolved": 0, "technologies": set()}
    )
    tech_stats: dict[str, dict] = defaultdict(
        lambda: {"technology": "", "total_mentions": 0, "advocated": 0, "concerns": 0, "commits": 0, "resolved": 0, "engineers": set()}
    )

    for edge in graph_store.edges:
        rel = edge["relation"]
        if edge["source_type"] == "Engineer":
            es = eng_stats[edge["source"]]
            es["engineer"] = edge["source"]
            es["total_edges"] += 1
            es["technologies"].add(edge["target"])
            if rel == "ADVOCATED_FOR":
                es["advocated"] += 1
            elif rel == "ARGUED_AGAINST":
                es["concerns"] += 1
            elif rel == "COMMITTED_CODE":
                es["commits"] += 1
            elif rel == "RESOLVED":
                es["resolved"] += 1

        ts = tech_stats[edge["target"]]
        ts["technology"] = edge["target"]
        ts["total_mentions"] += 1
        if edge["source_type"] == "Engineer":
            ts["engineers"].add(edge["source"])
        if rel in ("ADVOCATED_FOR", "MIGRATED_TO"):
            ts["advocated"] += 1
        elif rel == "ARGUED_AGAINST":
            ts["concerns"] += 1
        elif rel == "COMMITTED_CODE":
            ts["commits"] += 1
        elif rel == "RESOLVED":
            ts["resolved"] += 1

    engineer_metrics = [
        {
            "engineer": v["engineer"],
            "total_edges": v["total_edges"],
            "advocated": v["advocated"],
            "concerns": v["concerns"],
            "commits": v["commits"],
            "resolved": v["resolved"],
            "unique_technologies": len(v["technologies"]),
        }
        for v in eng_stats.values()
    ]
    engineer_metrics.sort(key=lambda x: x["total_edges"], reverse=True)

    technology_contention = [
        {
            "technology": v["technology"],
            "total_mentions": v["total_mentions"],
            "advocated": v["advocated"],
            "concerns": v["concerns"],
            "commits": v["commits"],
            "resolved": v["resolved"],
            "engineer_count": len(v["engineers"]),
            "contention_score": v["concerns"] * 25 + v["advocated"] * 10 + v["commits"] * 10,
        }
        for v in tech_stats.values()
    ]
    technology_contention.sort(key=lambda x: x["contention_score"], reverse=True)

    timestamps = sorted(str(r.get("timestamp", ""))[:10] for r in records if r.get("timestamp"))
    return {
        "overview": {
            "total_records": len(records),
            "total_nodes": len(graph_store.nodes),
            "total_edges": len(graph_store.edges),
            "demo_records": origin_counts.get("demo", 0),
            "live_records": origin_counts.get("live_ingested", 0),
            "date_range": {
                "start": timestamps[0] if timestamps else None,
                "end": timestamps[-1] if timestamps else None,
            },
        },
        "source_distribution": [
            {"source_kind": k, "count": v} for k, v in sorted(source_counts.items())
        ],
        "monthly_velocity": monthly_velocity,
        "engineer_metrics": engineer_metrics,
        "technology_contention": technology_contention,
    }
