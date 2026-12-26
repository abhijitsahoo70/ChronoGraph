"""
Apache Airflow DAG: chronograph_enterprise_forensics_ingestion
Extracts historical Slack messages, GitHub PRs, and Jira tickets,
normalizes timestamps, and emits Temporal Knowledge Graph triples.

Can also be executed standalone without an Airflow scheduler via:
    python dags/chronograph_ingestion_dag.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "backend" / "data"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.extractor.triple_extractor import extract_triples_from_records  # noqa: E402


def load_normalized_sources(data_dir: Path = DATA_DIR) -> list[dict]:
    """Loads and normalizes Slack, GitHub PR, and Jira JSON sources chronologically."""
    records: list[dict] = []

    slack_path = data_dir / "slack_messages.json"
    if slack_path.exists():
        for msg in json.loads(slack_path.read_text(encoding="utf-8")):
            records.append(
                {
                    "id": msg["id"],
                    "source_kind": "slack",
                    "author": msg.get("author", "Unknown"),
                    "role": msg.get("role", ""),
                    "timestamp": msg["timestamp"],
                    "location": msg.get("channel", "#general"),
                    "content": msg.get("text", ""),
                    "data_origin": "demo",
                    "raw": msg,
                }
            )

    pr_path = data_dir / "github_prs.json"
    if pr_path.exists():
        for pr in json.loads(pr_path.read_text(encoding="utf-8")):
            records.append(
                {
                    "id": pr["id"],
                    "source_kind": "github_pr",
                    "author": pr.get("author", "Unknown"),
                    "timestamp": pr["timestamp"],
                    "location": pr.get("repo", ""),
                    "content": f"{pr.get('title', '')}. {pr.get('summary', '')}".strip(),
                    "related_technologies": pr.get("related_technologies", []),
                    "data_origin": "demo",
                    "raw": pr,
                }
            )

    jira_path = data_dir / "jira_tickets.json"
    if jira_path.exists():
        for ticket in json.loads(jira_path.read_text(encoding="utf-8")):
            records.append(
                {
                    "id": ticket["id"],
                    "source_kind": "jira",
                    "author": ticket.get("assignee", "Unknown"),
                    "timestamp": ticket["timestamp"],
                    "location": f"Priority: {ticket.get('priority', 'Medium')}",
                    "status": ticket.get("status", "Open"),
                    "content": f"{ticket.get('title', '')}. {ticket.get('summary', '')}".strip(),
                    "data_origin": "demo",
                    "raw": ticket,
                }
            )

    records.sort(key=lambda item: (item["timestamp"], item["id"]))
    return records


def run_ingestion_pipeline(data_dir: Path = DATA_DIR) -> dict:
    """Executes extraction + chronological triple generation and returns pipeline summary."""
    records = load_normalized_sources(data_dir=data_dir)
    triples = extract_triples_from_records(records)
    return {
        "status": "completed",
        "executed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "data_origin": "demo",
        "records_ingested": len(records),
        "triples_extracted": len(triples),
        "records": records,
        "triples": triples,
    }


def ingest_custom_records(custom_records: list[dict], existing_records: list[dict] | None = None) -> dict:
    """Ingests user-supplied real records alongside optional existing records without masking origin."""
    normalized_live: list[dict] = []
    for item in custom_records:
        rec = dict(item)
        rec["data_origin"] = "live_ingested"
        normalized_live.append(rec)

    combined = list(existing_records or []) + normalized_live
    combined.sort(key=lambda item: (item["timestamp"], item["id"]))
    triples = extract_triples_from_records(combined)
    return {
        "status": "completed",
        "executed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "records_ingested": len(combined),
        "live_records_added": len(normalized_live),
        "triples_extracted": len(triples),
        "records": combined,
        "triples": triples,
    }


# Optional Apache Airflow DAG registration when airflow is installed
try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator

    default_args = {
        "owner": "abhijit-sahoo",
        "depends_on_past": False,
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    }

    with DAG(
        dag_id="chronograph_enterprise_forensics_ingestion",
        default_args=default_args,
        description="Ingests Slack, GitHub PR, and Jira history into Temporal GraphRAG triples",
        schedule_interval="@daily",
        start_date=datetime(2026, 12, 14),
        catchup=False,
        tags=["chronograph", "graphrag", "forensics"],
    ) as dag:
        ingest_and_extract = PythonOperator(
            task_id="ingest_and_extract_temporal_triples",
            python_callable=run_ingestion_pipeline,
        )
except ImportError:
    dag = None


if __name__ == "__main__":
    summary = run_ingestion_pipeline()
    print(
        f"[ChronoGraph DAG] Ingested {summary['records_ingested']} records -> "
        f"{summary['triples_extracted']} temporal triples."
    )
