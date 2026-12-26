"""
Temporal Triple Extractor for ChronoGraph.
Supports optional LLM extraction (Groq / OpenAI JSON mode) with a fast,
deterministic NLP rule-based fallback so ingestion works reliably offline.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, asdict
from typing import Iterable

TECH_CANONICAL = [
    ("AWS EKS", ["aws eks", "eks", "aws rds", "aws iam", "aws"]),
    ("GCP GKE", ["gcp gke", "gke autopilot", "gke", "gcp"]),
    ("GCP Cloud KMS", ["cloud kms", "kms", "workload identity"]),
    ("BigQuery", ["bigquery"]),
    ("Cloud SQL", ["cloud sql"]),
    ("PostgreSQL", ["postgresql", "postgres"]),
    ("PgBouncer", ["pgbouncer"]),
    ("Terraform", ["terraform"]),
    ("SOC2 Compliance", ["soc2", "compliance"]),
    ("JWT", ["jwt", "jwts"]),
    ("Redis", ["redis"]),
]


@dataclass(frozen=True)
class TemporalTriple:
    """Represents a single timestamped knowledge graph edge."""

    source: str
    source_type: str
    relation: str
    target: str
    target_type: str
    timestamp: str
    source_id: str
    source_kind: str
    quote: str
    data_origin: str = "demo"

    def to_dict(self) -> dict:
        return asdict(self)


def detect_technologies(text: str) -> list[str]:
    """Extracts canonical technology names mentioned in raw engineering text."""
    lowered = text.lower()
    found: list[str] = []
    for canonical, aliases in TECH_CANONICAL:
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", lowered):
                if canonical not in found:
                    found.append(canonical)
                break
    return found


def classify_stance(text: str) -> str:
    """Classifies whether an engineer is advocating for or raising concerns against a change."""
    lowered = text.lower()
    concern_markers = (
        "hold on",
        "delay",
        "concern",
        "block",
        "blocking",
        "only if",
        "risk",
        "exhaustion",
        "parity gap",
    )
    if any(marker in lowered for marker in concern_markers):
        return "ARGUED_AGAINST"
    return "ADVOCATED_FOR"


class TemporalTripleExtractor:
    """Extracts timestamped (Entity)-[RELATION]->(Entity) triples from normalized records."""

    def __init__(self, use_llm: bool = False) -> None:
        self.use_llm = use_llm

    def extract_record(self, record: dict) -> list[TemporalTriple]:
        """Extracts one or more temporal triples from a single normalized record."""
        if self.use_llm and os.getenv("OPENAI_API_KEY"):
            llm_triples = self._try_openai_extraction(record)
            if llm_triples:
                return llm_triples

        return self._deterministic_extract(record)

    def _deterministic_extract(self, record: dict) -> list[TemporalTriple]:
        content = str(record.get("content", ""))
        author = str(record.get("author") or "Unknown Engineer")
        timestamp = str(record.get("timestamp", ""))
        source_id = str(record.get("id", ""))
        source_kind = str(record.get("source_kind", "unknown"))
        data_origin = str(record.get("data_origin", "demo"))
        techs = detect_technologies(content)
        explicit_techs = record.get("related_technologies") or []
        for tech in explicit_techs:
            if tech not in techs:
                techs.append(tech)

        triples: list[TemporalTriple] = []
        quote = content.strip()[:220]

        if source_kind in ("slack", "custom"):
            stance = classify_stance(content)
            for tech in techs:
                triples.append(
                    TemporalTriple(
                        source=author,
                        source_type="Engineer",
                        relation=stance,
                        target=tech,
                        target_type="Technology",
                        timestamp=timestamp,
                        source_id=source_id,
                        source_kind=source_kind,
                        quote=quote,
                        data_origin=data_origin,
                    )
                )
            if "migrated from aws" in content.lower() or "switched" in content.lower():
                if "AWS EKS" in techs and "GCP GKE" in techs:
                    triples.append(
                        TemporalTriple(
                            source="Platform Architecture",
                            source_type="Decision",
                            relation="MIGRATED_TO",
                            target="GCP GKE",
                            target_type="Technology",
                            timestamp=timestamp,
                            source_id=source_id,
                            source_kind=source_kind,
                            quote=quote,
                            data_origin=data_origin,
                        )
                    )

        elif source_kind == "github_pr":
            for tech in techs:
                triples.append(
                    TemporalTriple(
                        source=author,
                        source_type="Engineer",
                        relation="COMMITTED_CODE",
                        target=tech,
                        target_type="Technology",
                        timestamp=timestamp,
                        source_id=source_id,
                        source_kind=source_kind,
                        quote=quote,
                        data_origin=data_origin,
                    )
                )

        elif source_kind == "jira":
            action_relation = "RESOLVED" if str(record.get("status", "")).lower() == "done" else "TRACKED"
            for tech in techs:
                triples.append(
                    TemporalTriple(
                        source=author,
                        source_type="Engineer",
                        relation=action_relation,
                        target=tech,
                        target_type="Technology",
                        timestamp=timestamp,
                        source_id=source_id,
                        source_kind=source_kind,
                        quote=quote,
                        data_origin=data_origin,
                    )
                )

        return triples

    def _try_openai_extraction(self, record: dict) -> list[TemporalTriple]:
        """Optional OpenAI-compatible structured JSON extraction hook."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return []

        from .prompts import EXTRACTION_SYSTEM_PROMPT, build_extraction_prompt

        payload = {
            "model": os.getenv("CHRONOGRAPH_LLM_MODEL", "gpt-4o-mini"),
            "temperature": 0,
            "messages": [
                {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                {"role": "user", "content": build_extraction_prompt(record)},
            ],
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_content = data["choices"][0]["message"]["content"]
            items = json.loads(raw_content)
            return [
                TemporalTriple(
                    source=item["source"],
                    source_type=item.get("source_type", "Entity"),
                    relation=item["relation"],
                    target=item["target"],
                    target_type=item.get("target_type", "Entity"),
                    timestamp=record.get("timestamp", item.get("timestamp", "")),
                    source_id=record.get("id", item.get("source_id", "")),
                    source_kind=record.get("source_kind", "llm"),
                    quote=item.get("quote", str(record.get("content", ""))[:200]),
                )
                for item in items
                if isinstance(item, dict) and "source" in item and "relation" in item and "target" in item
            ]
        except Exception:
            return []


def extract_triples_from_records(records: Iterable[dict], use_llm: bool = False) -> list[dict]:
    """Batch-extracts sorted temporal triples from normalized records."""
    extractor = TemporalTripleExtractor(use_llm=use_llm)
    all_triples: list[TemporalTriple] = []
    for rec in records:
        all_triples.extend(extractor.extract_record(rec))
    all_triples.sort(key=lambda t: (t.timestamp, t.source_id))
    return [t.to_dict() for t in all_triples]
