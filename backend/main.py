"""
ChronoGraph FastAPI Enterprise Forensics API Server
Exposes:
- System & Governance Status (/api/health, /api/system/status)
- Ingestion & Triple Extraction (/api/ingest, /api/ingest/records, /api/sources, /api/triples)
- Temporal Graph Store & Subgraph Cypher Engine (/api/graph)
- Graph Audit & Anti-Hallucination Accuracy (/api/audit)
- Temporal Routing, Summarization & Multi-Turn Forensics Q&A (/api/ask, /api/communities, /api/reset-chat)
"""

from __future__ import annotations

import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.analytics.historical_metrics import compute_historical_analytics  # noqa: E402
from backend.audit.contradiction_detector import detect_contradictions  # noqa: E402
from backend.audit.graph_audit import run_graph_audit  # noqa: E402
from backend.config import get_settings  # noqa: E402
from backend.graph.temporal_store import TemporalGraphStore  # noqa: E402
from backend.graph.time_travel import compare_snapshots  # noqa: E402
from backend.rag.community_summarizer import summarize_monthly_communities  # noqa: E402
from backend.rag.conversation_memory import ConversationMemory  # noqa: E402
from backend.rag.decision_tracker import build_decision_evolutions  # noqa: E402
from backend.rag.langchain_engine import TemporalGraphRAGEngine  # noqa: E402
from backend.rag.temporal_router import route_question  # noqa: E402
from backend.schemas import AskRequest, CustomIngestRequest, ResetChatRequest  # noqa: E402
from dags.chronograph_ingestion_dag import (  # noqa: E402
    ingest_custom_records,
    run_ingestion_pipeline,
)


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
    session_id: str = "default",
    memory: ConversationMemory | None = None,
) -> dict:
    """Routes question temporally, maintains multi-turn context, and synthesizes cited report."""
    if graph_store is None:
        graph_store = TemporalGraphStore()
        graph_store.ingest_triples(pipeline_data["triples"])

    resolved_query = question
    followup_context = None
    if memory is not None:
        resolved_query, followup_context = memory.resolve_query(session_id, question)

    plan = route_question(
        question=question,
        resolved_query=resolved_query,
        explicit_start=start_date,
        explicit_end=end_date,
    )

    subgraph = graph_store.query_subgraph(
        question=" ".join(plan.keywords) if plan.keywords else resolved_query,
        start_date=plan.start_date,
        end_date=plan.end_date,
    )

    selected = subgraph["edges"]
    if plan.relation_filter:
        rel_filtered = [e for e in selected if e["relation"] == plan.relation_filter]
        if rel_filtered:
            selected = rel_filtered

    records_by_id = {r["id"]: r for r in pipeline_data["records"]}
    seen_sources: list[str] = []
    citations: list[dict] = []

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
                    "data_origin": rec.get("data_origin", edge.get("data_origin", "demo")),
                }
            )

    active_techs = {e["target"] for e in selected}
    all_contradictions = detect_contradictions(graph_store)["contradictions"]
    related_contradictions = [c for c in all_contradictions if c["technology"] in active_techs]

    engine = TemporalGraphRAGEngine(settings=get_settings())
    synthesis = engine.synthesize(
        question=question,
        plan=plan,
        edges=selected,
        contradictions=related_contradictions,
    )

    if memory is not None:
        memory.record_turn(
            session_id=session_id,
            question=question,
            answer=synthesis["answer"],
            nodes=subgraph["nodes"],
            citations=citations,
        )

    return {
        "question": question,
        "route_plan": plan.to_dict(),
        "followup_context": followup_context,
        "reasoning_mode": synthesis["reasoning_mode"],
        "reasoning_steps": synthesis["reasoning_steps"],
        "llm_provider": synthesis["llm_provider"],
        "contradictions": related_contradictions,
        "answer": synthesis["answer"],
        "matched_triples": selected,
        "citations": citations,
        "subgraph": {
            "nodes": subgraph["nodes"],
            "edges": selected,
        },
        "timeline_buckets": subgraph["timeline_buckets"],
        "cypher_preview": subgraph["cypher"],
    }


PIPELINE_CACHE, GRAPH_STORE = build_runtime_state()
CONVERSATION_MEMORY = ConversationMemory()

app = FastAPI(
    title="ChronoGraph – Enterprise Historical Intelligence API",
    description="Temporal Knowledge Graph, Cypher Retrieval, Decision Forensics & Contradiction Analysis",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _data_origin_counts() -> dict:
    records = PIPELINE_CACHE.get("records", [])
    demo_records = sum(1 for r in records if r.get("data_origin", "demo") == "demo")
    live_records = sum(1 for r in records if r.get("data_origin") == "live_ingested")
    return {
        "demo_records": demo_records,
        "live_records": live_records,
        **GRAPH_STORE.get_origin_summary(),
    }


@app.get("/api/health")
def health_check() -> dict:
    settings = get_settings()
    neo4j_status = GRAPH_STORE.verify_neo4j_connectivity()
    return {
        "status": "healthy",
        "service": "ChronoGraph Temporal GraphRAG API",
        "records": PIPELINE_CACHE["records_ingested"],
        "triples": PIPELINE_CACHE["triples_extracted"],
        "nodes": len(GRAPH_STORE.nodes),
        "neo4j_mode": neo4j_status["mode"],
        "reasoning_mode": settings.get_public_status()["reasoning_mode"],
        "data_origins": _data_origin_counts(),
    }


@app.get("/api/system/status")
def system_status() -> dict:
    settings = get_settings()
    neo4j_status = GRAPH_STORE.verify_neo4j_connectivity()
    return {
        **settings.get_public_status(),
        "neo4j": neo4j_status,
        "data_origins": _data_origin_counts(),
    }


@app.get("/api/sources")
def list_sources(origin: str | None = Query(default=None)) -> dict:
    records = PIPELINE_CACHE["records"]
    if origin in ("demo", "live_ingested"):
        records = [r for r in records if r.get("data_origin", "demo") == origin]
    return {
        "count": len(records),
        "records": records,
    }


@app.get("/api/triples")
def list_triples() -> dict:
    return {
        "node_count": len(GRAPH_STORE.nodes),
        "edge_count": len(GRAPH_STORE.edges),
        "nodes": sorted(GRAPH_STORE.nodes.keys()),
        "triples": GRAPH_STORE.edges,
    }


@app.get("/api/graph")
def get_subgraph(
    q: str = Query(default=""),
    from_date: str | None = Query(default=None, alias="from"),
    to_date: str | None = Query(default=None, alias="to"),
) -> dict:
    subgraph = GRAPH_STORE.query_subgraph(
        question=q,
        start_date=from_date,
        end_date=to_date,
    )
    return {
        "node_count": len(subgraph["nodes"]),
        "edge_count": len(subgraph["edges"]),
        **subgraph,
    }


@app.get("/api/audit")
def get_graph_audit() -> dict:
    return run_graph_audit(PIPELINE_CACHE["records"], GRAPH_STORE)


@app.get("/api/communities")
def get_communities() -> dict:
    communities = summarize_monthly_communities(GRAPH_STORE)
    return {
        "month_count": len(communities),
        "communities": communities,
    }


@app.get("/api/timetravel/compare")
def get_timetravel_comparison(
    date_a: str = Query(default="2023-03-31", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_b: str = Query(default="2023-06-30", pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> dict:
    return compare_snapshots(GRAPH_STORE, date_a=date_a, date_b=date_b)


@app.get("/api/decisions")
def get_decision_evolutions() -> dict:
    decisions = build_decision_evolutions(GRAPH_STORE, PIPELINE_CACHE["records"])
    return {
        "decision_count": len(decisions),
        "decisions": decisions,
    }


@app.get("/api/contradictions")
def get_contradictions(
    technology: str | None = Query(default=None),
    status: str | None = Query(default=None),
) -> dict:
    return detect_contradictions(GRAPH_STORE, technology=technology, status=status)


@app.get("/api/analytics")
def get_historical_analytics() -> dict:
    return compute_historical_analytics(PIPELINE_CACHE["records"], GRAPH_STORE)


@app.post("/api/ingest")
def reingest_demo_dataset() -> dict:
    global PIPELINE_CACHE, GRAPH_STORE
    PIPELINE_CACHE, GRAPH_STORE = build_runtime_state()
    neo4j_sync = GRAPH_STORE.sync_to_neo4j_if_configured()
    return {
        "status": PIPELINE_CACHE["status"],
        "data_origin": "demo",
        "records_ingested": PIPELINE_CACHE["records_ingested"],
        "triples_extracted": PIPELINE_CACHE["triples_extracted"],
        "nodes_indexed": len(GRAPH_STORE.nodes),
        "neo4j_sync": neo4j_sync,
        "cypher_sample": GRAPH_STORE.generate_cypher_ingest()[:3],
    }


@app.post("/api/ingest/records")
def ingest_live_records(payload: CustomIngestRequest) -> dict:
    global PIPELINE_CACHE, GRAPH_STORE
    incoming = [item.model_dump() for item in payload.records]
    base_records = [] if payload.replace_demo else PIPELINE_CACHE["records"]
    PIPELINE_CACHE = ingest_custom_records(incoming, existing_records=base_records)
    GRAPH_STORE = TemporalGraphStore()
    GRAPH_STORE.ingest_triples(PIPELINE_CACHE["triples"])
    neo4j_sync = GRAPH_STORE.sync_to_neo4j_if_configured()
    return {
        "status": PIPELINE_CACHE["status"],
        "data_origin": "live_ingested",
        "live_records_added": PIPELINE_CACHE["live_records_added"],
        "records_ingested": PIPELINE_CACHE["records_ingested"],
        "triples_extracted": PIPELINE_CACHE["triples_extracted"],
        "nodes_indexed": len(GRAPH_STORE.nodes),
        "neo4j_sync": neo4j_sync,
        "data_origins": _data_origin_counts(),
    }


@app.post("/api/ask")
def ask_forensics(payload: AskRequest) -> dict:
    return answer_forensics_question(
        question=payload.question,
        pipeline_data=PIPELINE_CACHE,
        graph_store=GRAPH_STORE,
        start_date=payload.start_date,
        end_date=payload.end_date,
        session_id=payload.session_id,
        memory=CONVERSATION_MEMORY,
    )


@app.post("/api/reset-chat")
def reset_chat(payload: ResetChatRequest) -> dict:
    CONVERSATION_MEMORY.clear_session(payload.session_id)
    return {"status": "cleared", "session_id": payload.session_id}


def main() -> None:
    settings = get_settings()
    uvicorn.run(app, host="127.0.0.1", port=settings.port)


if __name__ == "__main__":
    main()
