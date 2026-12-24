"""
Community Summarization Engine (Week 4 Deliverable).

Clusters temporal knowledge graph edges by calendar month (`YYYY-MM`) and synthesizes
concise paragraph summaries capturing engineers involved, debated technologies,
concerns raised, code committed, and cited evidence IDs.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from backend.graph.temporal_store import TemporalGraphStore

MONTH_LABELS = {
    "01": "January", "02": "February", "03": "March", "04": "April",
    "05": "May", "06": "June", "07": "July", "08": "August",
    "09": "September", "10": "October", "11": "November", "12": "December",
}


def format_month_label(ym: str) -> str:
    if len(ym) >= 7 and ym[4] == "-":
        return f"{MONTH_LABELS.get(ym[5:7], ym[5:7])} {ym[:4]}"
    return ym


def summarize_monthly_communities(graph_store: TemporalGraphStore) -> list[dict]:
    """Groups graph clusters chronologically by month and builds narrative community summaries."""
    edges_by_month: dict[str, list[dict]] = defaultdict(list)
    for edge in graph_store.edges:
        edges_by_month[edge["month"]].append(edge)

    summaries: list[dict] = []
    for month in sorted(edges_by_month):
        month_edges = edges_by_month[month]
        engineers = sorted({e["source"] for e in month_edges if e["source_type"] == "Engineer"})
        technologies = [t for t, _ in Counter(e["target"] for e in month_edges).most_common(5)]
        source_ids = sorted({e["source_id"] for e in month_edges})

        advocated = sorted({e["target"] for e in month_edges if e["relation"] == "ADVOCATED_FOR"})
        concerns = sorted({e["target"] for e in month_edges if e["relation"] == "ARGUED_AGAINST"})
        commits = sorted({e["source_id"] for e in month_edges if e["relation"] == "COMMITTED_CODE"})
        resolved = sorted({e["source_id"] for e in month_edges if e["relation"] == "RESOLVED"})

        sentences = [
            f"In {format_month_label(month)}, {', '.join(engineers) if engineers else 'the engineering team'} "
            f"recorded {len(month_edges)} graph interactions across {', '.join(technologies)}."
        ]
        if advocated:
            sentences.append(f"Key proposals advocated for: {', '.join(advocated)}.")
        if concerns:
            sentences.append(f"Engineering concerns or blockers flagged around: {', '.join(concerns)}.")
        if commits:
            sentences.append(f"Implementation landed via GitHub PR(s): {', '.join(commits)}.")
        if resolved:
            sentences.append(f"Tracking milestone(s) resolved: {', '.join(resolved)}.")

        summaries.append(
            {
                "month": month,
                "label": format_month_label(month),
                "event_count": len(month_edges),
                "engineers": engineers,
                "top_technologies": technologies,
                "citations": source_ids,
                "summary": " ".join(sentences),
            }
        )

    return summaries
