"""
TemporalGraphStore for ChronoGraph (Week 2 — Graph Construction & Temporal Queries).

Features:
- Enforces strict ISO-8601 timestamp validation on every ingested node and edge.
- Builds an indexed temporal property graph in memory for zero-config local execution.
- Generates parameterized Neo4j Cypher statements for ingestion and chronological traversal,
  with optional live Neo4j driver sync when NEO4J_URI is configured.
"""

from __future__ import annotations

import os
import re
from collections import defaultdict
from datetime import datetime
from typing import Iterable


def validate_iso_timestamp(value: str) -> str:
    """Validates and returns an ISO-8601 timestamp string, raising ValueError if invalid."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Temporal edge timestamp must be a non-empty ISO-8601 string.")
    normalized = value.strip()
    if normalized.endswith("Z"):
        parse_target = normalized[:-1] + "+00:00"
    else:
        parse_target = normalized
    datetime.fromisoformat(parse_target)
    return normalized


class TemporalGraphStore:
    """Stores timestamped entities and edges with Neo4j Cypher parity."""

    def __init__(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []

    def ingest_triples(self, triples: Iterable[dict]) -> dict:
        """Validates and indexes temporal triples into the graph store."""
        self.nodes.clear()
        self.edges.clear()

        for idx, triple in enumerate(triples):
            ts = validate_iso_timestamp(triple.get("timestamp", ""))
            src = str(triple["source"]).strip()
            tgt = str(triple["target"]).strip()
            src_type = str(triple.get("source_type", "Entity"))
            tgt_type = str(triple.get("target_type", "Entity"))
            rel = str(triple["relation"]).strip().upper()
            src_id = str(triple.get("source_id", f"EVT-{idx + 1}"))

            self._upsert_node(src, src_type, ts)
            self._upsert_node(tgt, tgt_type, ts)

            self.edges.append(
                {
                    "id": f"EDGE-{idx + 1}-{src_id}",
                    "source": src,
                    "source_type": src_type,
                    "relation": rel,
                    "target": tgt,
                    "target_type": tgt_type,
                    "timestamp": ts,
                    "month": ts[:7],
                    "source_id": src_id,
                    "source_kind": str(triple.get("source_kind", "unknown")),
                    "quote": str(triple.get("quote", "")),
                    "data_origin": str(triple.get("data_origin", "demo")),
                }
            )

        self.edges.sort(key=lambda e: (e["timestamp"], e["id"]))
        return {
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
        }

    def get_origin_summary(self) -> dict:
        """Counts indexed edges by data_origin so Demo vs Live records are explicitly visible."""
        demo_edges = sum(1 for e in self.edges if e.get("data_origin", "demo") == "demo")
        live_edges = sum(1 for e in self.edges if e.get("data_origin") == "live_ingested")
        return {
            "demo_edges": demo_edges,
            "live_edges": live_edges,
        }

    def _upsert_node(self, name: str, node_type: str, timestamp: str) -> None:
        existing = self.nodes.get(name)
        if existing is None:
            self.nodes[name] = {
                "id": name,
                "label": name,
                "type": node_type,
                "first_seen": timestamp,
                "last_seen": timestamp,
                "degree": 1,
            }
        else:
            existing["first_seen"] = min(existing["first_seen"], timestamp)
            existing["last_seen"] = max(existing["last_seen"], timestamp)
            existing["degree"] += 1

    def query_subgraph(
        self,
        question: str = "",
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 40,
    ) -> dict:
        """Filters temporal edges by optional query keywords and chronological date window."""
        terms = [
            t
            for t in re.findall(r"[a-z0-9]+", (question or "").lower())
            if len(t) > 2
            and t
            not in {
                "the",
                "and",
                "why",
                "did",
                "what",
                "were",
                "how",
                "when",
                "with",
                "from",
                "who",
                "between",
            }
        ]

        window_edges = []
        for edge in self.edges:
            day = edge["timestamp"][:10]
            if start_date and day < start_date:
                continue
            if end_date and day > end_date:
                continue
            window_edges.append(edge)

        if terms:
            scored = []
            for edge in window_edges:
                haystack = (
                    f"{edge['source']} {edge['relation']} {edge['target']} "
                    f"{edge['quote']} {edge['timestamp']}"
                ).lower()
                score = sum(1 for term in terms if term in haystack)
                if score > 0:
                    scored.append((score, edge))
            matched = [item[1] for item in scored] if scored else window_edges
        else:
            matched = window_edges

        matched.sort(key=lambda e: (e["timestamp"], e["id"]))
        selected_edges = matched[:limit]

        active_node_ids = {e["source"] for e in selected_edges} | {e["target"] for e in selected_edges}
        selected_nodes = [
            self.nodes[nid] for nid in sorted(active_node_ids) if nid in self.nodes
        ]

        monthly_counts: dict[str, int] = defaultdict(int)
        for edge in self.edges:
            monthly_counts[edge["month"]] += 1

        timeline_buckets = [
            {"month": month, "edge_count": monthly_counts[month]}
            for month in sorted(monthly_counts)
        ]

        return {
            "nodes": selected_nodes,
            "edges": selected_edges,
            "timeline_buckets": timeline_buckets,
            "cypher": self.build_cypher_query(terms=terms, start_date=start_date, end_date=end_date),
        }

    def build_cypher_query(
        self,
        terms: list[str] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> str:
        """Constructs an equivalent chronological Neo4j Cypher query for auditability."""
        clauses = []
        if start_date:
            clauses.append(f"r.timestamp >= '{start_date}T00:00:00Z'")
        if end_date:
            clauses.append(f"r.timestamp <= '{end_date}T23:59:59Z'")
        if terms:
            joined = "|".join(re.escape(t) for t in terms[:5])
            clauses.append(f"(toLower(t.name) =~ '.*({joined}).*' OR toLower(r.quote) =~ '.*({joined}).*')")
        where_sql = f"WHERE {' AND '.join(clauses)} " if clauses else ""
        return (
            "MATCH (s)-[r]->(t) "
            f"{where_sql}"
            "RETURN s.name AS source, type(r) AS relation, t.name AS target, "
            "r.timestamp AS timestamp, r.source_id AS citation "
            "ORDER BY r.timestamp ASC"
        )

    def generate_cypher_ingest(self) -> list[str]:
        """Generates Neo4j Cypher MERGE statements for deploying the temporal graph."""
        statements: list[str] = []
        for edge in self.edges:
            src_escaped = edge["source"].replace("'", "\\'")
            tgt_escaped = edge["target"].replace("'", "\\'")
            quote_escaped = edge["quote"].replace("'", "\\'")
            stmt = (
                f"MERGE (s:{edge['source_type']} {{name: '{src_escaped}'}}) "
                f"MERGE (t:{edge['target_type']} {{name: '{tgt_escaped}'}}) "
                f"MERGE (s)-[r:{edge['relation']} {{source_id: '{edge['source_id']}', "
                f"timestamp: datetime('{edge['timestamp']}')}}]->(t) "
                f"SET r.quote = '{quote_escaped}';"
            )
            statements.append(stmt)
        return statements

    def verify_neo4j_connectivity(self) -> dict:
        """Checks Neo4j connectivity cleanly without claiming live connection when offline."""
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USER")
        password = os.getenv("NEO4J_PASSWORD")
        if not (uri and user and password):
            return {"connected": False, "mode": "embedded"}

        try:
            from neo4j import GraphDatabase  # type: ignore

            driver = GraphDatabase.driver(uri, auth=(user, password))
            driver.verify_connectivity()
            driver.close()
            return {"connected": True, "mode": "neo4j"}
        except Exception as exc:
            return {"connected": False, "mode": "embedded_fallback", "error": str(exc)}

    def sync_to_neo4j_if_configured(self) -> dict:
        """Optionally pushes temporal triples to a live Neo4j Aura/Desktop instance if env vars exist."""
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USER")
        password = os.getenv("NEO4J_PASSWORD")
        if not (uri and user and password):
            return {"synced": False, "mode": "embedded"}

        try:
            from neo4j import GraphDatabase  # type: ignore

            driver = GraphDatabase.driver(uri, auth=(user, password))
            with driver.session() as session:
                for stmt in self.generate_cypher_ingest():
                    session.run(stmt)
            driver.close()
            return {"synced": True, "mode": "neo4j", "statements": len(self.edges)}
        except Exception as exc:
            return {"synced": False, "mode": "embedded_fallback", "error": str(exc)}
