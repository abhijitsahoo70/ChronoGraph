# ChronoGraph Architecture Guide

ChronoGraph implements an end-to-end **Temporal GraphRAG** architecture for enterprise engineering forensics across Slack discussions, GitHub Pull Requests, and Jira tickets.

## Core Pipeline Stages

1. **Ingestion Layer (`dags/chronograph_ingestion_dag.py`)**
   - Normalizes heterogeneous engineering events (`slack_messages.json`, `github_prs.json`, `jira_tickets.json`) into chronologically sorted records.
   - Exposes an Apache Airflow `@daily` DAG alongside standalone execution.

2. **Temporal Triple Extraction (`backend/extractor/triple_extractor.py`)**
   - Converts raw messages into structured `(Entity)-[RELATION {timestamp}]->(Entity)` triples.
   - Classifies engineering stance (`ADVOCATED_FOR`, `ARGUED_AGAINST`, `COMMITTED_CODE`, `RESOLVED`, `MIGRATED_TO`).

3. **Temporal Graph Store & Cypher Engine (`backend/graph/temporal_store.py`)**
   - Validates strict ISO-8601 timestamps on every ingested triple.
   - Indexes typed nodes (`Engineer`, `Technology`, `Decision`) and generates Neo4j Cypher `MERGE` and chronological `MATCH` queries with optional live Neo4j driver sync.

4. **Mid-Review Graph Audit (`backend/audit/graph_audit.py`)**
   - Verifies 100% grounding precision against original source quotes (`hallucinated_triples == 0`).
   - Ranks contested technologies and engineer participation using Cypher audit queries.

5. **Temporal Routing & Summarization (`backend/rag/`)**
   - `temporal_router.py`: Extracts temporal windows (`Q1`, `May 2023`, `2023`) and query intents.
   - `community_summarizer.py`: Aggregates monthly clusters into concise narrative summaries.
   - `conversation_memory.py`: Resolves follow-up pronouns across multi-turn sessions.
