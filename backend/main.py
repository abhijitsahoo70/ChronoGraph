"""
ChronoGraph Backend Server (Zero-dependency Python stdlib HTTP server)
Exposes ingestion sources, TemporalGraphStore Cypher subgraphs, and forensics Q&A.
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.graph.temporal_store import TemporalGraphStore  # noqa: E402
from dags.chronograph_ingestion_dag import run_ingestion_pipeline  # noqa: E402


def build_runtime_state() -> tuple[dict, TemporalGraphStore]:
    pipeline_data = run_ingestion_pipeline()
    store = TemporalGraphStore()
    store.ingest_triples(pipeline_data["triples"])
    return pipeline_data, store


def answer_forensics_question(
    question: str,
    pipeline_data: dict,
    graph_store: TemporalGraphStore | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """Retrieves matching temporal subgraph chronologically and synthesizes a cited summary."""
    if graph_store is None:
        graph_store = TemporalGraphStore()
        graph_store.ingest_triples(pipeline_data["triples"])

    subgraph = graph_store.query_subgraph(
        question=question,
        start_date=start_date,
        end_date=end_date,
    )
    selected = subgraph["edges"]
    records_by_id = {r["id"]: r for r in pipeline_data["records"]}

    seen_sources: list[str] = []
    citations: list[dict] = []
    timeline_lines: list[str] = []

    for edge in selected:
        src_id = edge["source_id"]
        if src_id not in seen_sources:
            seen_sources.append(src_id)
            rec = records_by_id.get(src_id, {})
            citations.append(
                {
                    "source_id": src_id,
                    "source_kind": edge["source_kind"],
                    "author": rec.get("author", edge["source"]),
                    "timestamp": edge["timestamp"],
                    "location": rec.get("location", ""),
                    "content": rec.get("content", edge["quote"]),
                }
            )
            date_label = edge["timestamp"][:10]
            timeline_lines.append(
                f"• [{date_label}] {edge['source']} ({edge['relation'].replace('_', ' ').lower()}) "
                f"{edge['target']} — \"{edge['quote']}\" [{src_id}]"
            )

    narrative = (
        f"Chronological Forensic Report for: \"{question}\"\n\n"
        + "\n".join(timeline_lines)
        if timeline_lines
        else "No matching historical events were found in the selected time window."
    )

    return {
        "question": question,
        "answer": narrative,
        "matched_triples": selected,
        "citations": citations,
        "subgraph": {
            "nodes": subgraph["nodes"],
            "edges": subgraph["edges"],
        },
        "timeline_buckets": subgraph["timeline_buckets"],
        "cypher_preview": subgraph["cypher"],
    }


PIPELINE_CACHE, GRAPH_STORE = build_runtime_state()


class ChronoGraphHandler(BaseHTTPRequestHandler):
    """REST JSON API handler with CORS enabled for the ChronoGraph React frontend."""

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_json(204, {})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json(
                200,
                {
                    "status": "healthy",
                    "service": "ChronoGraph Temporal GraphRAG API",
                    "records": PIPELINE_CACHE["records_ingested"],
                    "triples": PIPELINE_CACHE["triples_extracted"],
                    "nodes": len(GRAPH_STORE.nodes),
                },
            )
            return

        if path == "/api/sources":
            self._send_json(
                200,
                {
                    "count": len(PIPELINE_CACHE["records"]),
                    "records": PIPELINE_CACHE["records"],
                },
            )
            return

        if path == "/api/triples":
            self._send_json(
                200,
                {
                    "node_count": len(GRAPH_STORE.nodes),
                    "edge_count": len(GRAPH_STORE.edges),
                    "nodes": sorted(GRAPH_STORE.nodes.keys()),
                    "triples": GRAPH_STORE.edges,
                },
            )
            return

        if path == "/api/graph":
            q = (params.get("q") or [""])[0]
            start_date = (params.get("from") or [None])[0]
            end_date = (params.get("to") or [None])[0]
            subgraph = GRAPH_STORE.query_subgraph(
                question=q,
                start_date=start_date,
                end_date=end_date,
            )
            self._send_json(
                200,
                {
                    "node_count": len(subgraph["nodes"]),
                    "edge_count": len(subgraph["edges"]),
                    **subgraph,
                },
            )
            return

        self._send_json(404, {"error": f"Route not found: {path}"})

    def do_POST(self) -> None:  # noqa: N802
        global PIPELINE_CACHE, GRAPH_STORE
        path = urlparse(self.path).path
        content_len = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"

        try:
            body = json.loads(raw_body or "{}")
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON request body"})
            return

        if path == "/api/ingest":
            PIPELINE_CACHE, GRAPH_STORE = build_runtime_state()
            self._send_json(
                200,
                {
                    "status": PIPELINE_CACHE["status"],
                    "records_ingested": PIPELINE_CACHE["records_ingested"],
                    "triples_extracted": PIPELINE_CACHE["triples_extracted"],
                    "nodes_indexed": len(GRAPH_STORE.nodes),
                    "cypher_sample": GRAPH_STORE.generate_cypher_ingest()[:3],
                },
            )
            return

        if path == "/api/ask":
            question = str(body.get("question", "")).strip()
            if not question:
                self._send_json(400, {"error": "Field 'question' is required"})
                return
            start_date = body.get("start_date")
            end_date = body.get("end_date")
            result = answer_forensics_question(
                question=question,
                pipeline_data=PIPELINE_CACHE,
                graph_store=GRAPH_STORE,
                start_date=start_date,
                end_date=end_date,
            )
            self._send_json(200, result)
            return

        self._send_json(404, {"error": f"Route not found: {path}"})

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    port = int(os.getenv("CHRONOGRAPH_PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), ChronoGraphHandler)
    print(f"ChronoGraph API running on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
