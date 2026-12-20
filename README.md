# ChronoGraph: Temporal GraphRAG for Enterprise Forensics

**ChronoGraph** is an individual Temporal Knowledge Graph + Retrieval-Augmented Generation (GraphRAG) forensics platform built to answer timeline and engineering decision questions across historical **Slack messages, GitHub PRs, and Jira tickets**.

## Why Temporal GraphRAG?
Standard vector-based RAG loses chronological order and entity-level relationships (e.g., *"Why did we switch from AWS to GCP in 2023, and what were the main engineering concerns?"*). ChronoGraph extracts timestamped `(Entity)-[RELATION {timestamp}]->(Entity)` triples, builds a temporal knowledge graph, and traces cited decisions month by month.

## Architecture Overview
- **`dags/`**: Apache Airflow-compatible ingestion DAGs for Slack, GitHub PR, and Jira history.
- **`backend/`**: Python extraction engine, temporal triple builder, graph store, and HTTP API server.
- **`frontend/`**: Modern React + Tailwind forensics Chat UI with timeline & citation inspector.
- **`tests/`**: Automated unit tests for ingestion, temporal triple extraction, and validation.

## Quick Start

### 1. Run Backend API & Tests
```bash
cd backend
python -m unittest discover -s ../tests -v
python main.py
```

### 2. Run Forensics Chat UI
```bash
cd frontend
npm install
npm run dev
```
