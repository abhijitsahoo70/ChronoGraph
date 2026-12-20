"""
ChronoGraph Backend Server (Zero-dependency Python stdlib HTTP server)
Exposes ingestion sources, temporal knowledge graph triples, and forensics Q&A.
"""

from __future__ import annotations

import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dags.chronograph_ingestion_dag import run_ingestion_pipeline  # noqa: E402


def answer_forensics_question(question: str, pipeline_data: dict) -> dict:
    """Retrieves matching temporal triples chronologically and synthesizes a cited summary."""
    query_terms = [
        t for t in re.findall(r"[a-z0-9]+", question.lower())
        if len(t) > 2 and t not in {"the", "and", "why", "did", "what", "were", "how", "when", "with", "from"}
    ]
    triples = pipeline_data["triples"]
    records_by_id = {r["id"]: r for r in pipeline_data["records"]}

    matched_triples = []
    for triple in triples:
        haystack = (
            f"{triple['source']} {triple['relation']} {triple['target']} "
            f"{triple['quote']} {triple['timestamp']}"
        ).lower()
        score = sum(1 for term in query_terms if term in haystack)
        if score > 0:
            matched_triples.append((score, triple))

    if not matched_triples:
        selected = triples[:8]
    else:
        # Sort by chronological order after keeping relevant matches
        relevant = [item[1] for item in matched_triples]
        relevant.sort(key=lambda t: (t["timestamp"], t["source_id"]))
        selected = relevant

    seen_sources: list[str] = []
    citations: list[dict] = []
    timeline_lines: list[str] = []

    for triple in selected:
        src_id = triple["source_id"]
        if src_id not in seen_sources:
            seen_sources.append(src_id)
            rec = records_by_id.get(src_id, {})
            citations.append(
                {
                    "source_id": src_id,
                    "source_kind": triple["source_kind"],
                    "author": rec.get("author", triple["source"]),
                    "timestamp": triple["timestamp"],
                    "location": rec.get("location", ""),
                    "content": rec.get("content", triple["quote"]),
                }
            )
            date_label = triple["timestamp"][:10]
            timeline_lines.append(
                f"• [{date_label}] {triple['source']} ({triple['relation'].replace('_', ' ').lower()}) "
                f"{triple['target']} — \"{triple['quote']}\" [{src_id}]"
            )

    narrative = (
        f"Chronological Forensic Report for: \"{question}\"\n\n"
        + "\n".join(timeline_lines)
        if timeline_lines
        else "No matching historical events were found in the ingested graph."
    )

    return {
        "question": question,
        "answer": narrative,
        "matched_triples": selected,
        "citations": citations,
        "cypher_preview": (
            "MATCH (e:Engineer)-[r {timestamp >= '2023-01-01'}]->(t:Technology) "
            "RETURN e.name, type(r), t.name, r.source_id ORDER BY r.timestamp ASC"
        ),
    }


PIPELINE_CACHE = run_ingestion_pipeline()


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
        path = urlparse(self.path).path

        if path == "/api/health":
            self._send_json(
                200,
                {
                    "status": "healthy",
                    "service": "ChronoGraph Temporal GraphRAG API",
                    "records": PIPELINE_CACHE["records_ingested"],
                    "triples": PIPELINE_CACHE["triples_extracted"],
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
            nodes = sorted(
                {t["source"] for t in PIPELINE_CACHE["triples"]}
                | {t["target"] for t in PIPELINE_CACHE["triples"]}
            )
            self._send_json(
                200,
                {
                    "node_count": len(nodes),
                    "edge_count": len(PIPELINE_CACHE["triples"]),
                    "nodes": nodes,
                    "triples": PIPELINE_CACHE["triples"],
                },
            )
            return

        self._send_json(404, {"error": f"Route not found: {path}"})

    def do_POST(self) -> None:  # noqa: N802
        global PIPELINE_CACHE
        path = urlparse(self.path).path
        content_len = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"

        try:
            body = json.loads(raw_body or "{}")
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON request body"})
            return

        if path == "/api/ingest":
            PIPELINE_CACHE = run_ingestion_pipeline()
            self._send_json(
                200,
                {
                    "status": PIPELINE_CACHE["status"],
                    "records_ingested": PIPELINE_CACHE["records_ingested"],
                    "triples_extracted": PIPELINE_CACHE["triples_extracted"],
                },
            )
            return

        if path == "/api/ask":
            question = str(body.get("question", "")).strip()
            if not question:
                self._send_json(400, {"error": "Field 'question' is required"})
                return
            result = answer_forensics_question(question, PIPELINE_CACHE)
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
