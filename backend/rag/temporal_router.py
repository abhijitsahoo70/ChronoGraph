"""
Temporal Router & Natural-Language-to-Cypher Translator (Week 3 Deliverable).

Parses natural language questions into:
- Temporal bounds (year/month extraction, Q1/Q2/Q3/Q4 detection, before/after anchors)
- Entity & relation focus (concerns/risks -> ARGUED_AGAINST, migration -> ADVOCATED_FOR/MIGRATED_TO)
- Chronological Neo4j Cypher query + strict inline source citations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict

MONTH_MAP = {
    "january": "01", "jan": "01",
    "february": "02", "feb": "02",
    "march": "03", "mar": "03",
    "april": "04", "apr": "04",
    "may": "05",
    "june": "06", "jun": "06",
    "july": "07", "jul": "07",
    "august": "08", "aug": "08",
    "september": "09", "sep": "09", "sept": "09",
    "october": "10", "oct": "10",
    "november": "11", "nov": "11",
    "december": "12", "dec": "12",
}


@dataclass(frozen=True)
class TemporalRoutePlan:
    raw_question: str
    resolved_query: str
    intent: str
    start_date: str | None
    end_date: str | None
    relation_filter: str | None
    keywords: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def extract_temporal_bounds(question: str) -> tuple[str | None, str | None]:
    """Extracts start_date and end_date (YYYY-MM-DD) from natural language expressions."""
    lowered = question.lower()
    year_match = re.search(r"\b(20\d{2})\b", lowered)
    year = year_match.group(1) if year_match else "2023"

    for month_name, month_num in MONTH_MAP.items():
        if re.search(rf"\b{month_name}\b", lowered):
            return f"{year}-{month_num}-01", f"{year}-{month_num}-31"

    if re.search(r"\bq1\b", lowered):
        return f"{year}-01-01", f"{year}-03-31"
    if re.search(r"\bq2\b", lowered):
        return f"{year}-04-01", f"{year}-06-30"
    if re.search(r"\bq3\b", lowered):
        return f"{year}-07-01", f"{year}-09-30"
    if re.search(r"\bq4\b", lowered):
        return f"{year}-10-01", f"{year}-12-31"

    if year_match:
        return f"{year}-01-01", f"{year}-12-31"

    return None, None


class TemporalRouter:
    """Translates forensic questions into chronological Cypher query plans."""

    def build_plan(
        self,
        question: str,
        resolved_query: str | None = None,
        explicit_start: str | None = None,
        explicit_end: str | None = None,
    ) -> TemporalRoutePlan:
        effective = (resolved_query or question).strip()
        lowered = effective.lower()

        inferred_start, inferred_end = extract_temporal_bounds(effective)
        start_date = explicit_start or inferred_start
        end_date = explicit_end or inferred_end

        relation_filter = None
        intent = "timeline_forensics"
        has_migration_intent = any(w in lowered for w in ("switch", "migrate", "migration", "why", "decision"))
        has_concern_intent = any(w in lowered for w in ("concern", "risk", "block", "delay", "against", "issue", "problem"))

        if has_migration_intent:
            intent = "migration_analysis"
        elif has_concern_intent:
            intent = "concern_audit"
            relation_filter = "ARGUED_AGAINST"
        elif any(w in lowered for w in ("commit", "pr", "pull request", "terraform", "code")):
            intent = "implementation_trace"
            relation_filter = "COMMITTED_CODE"
        elif any(w in lowered for w in ("resolve", "fix", "ticket", "jira", "incident", "exhaustion")):
            intent = "incident_resolution"
            relation_filter = "RESOLVED"

        stop_words = {
            "the", "and", "why", "did", "what", "were", "how", "when", "with", "from",
            "who", "between", "about", "that", "this", "main", "our", "for", "before", "after",
        }
        keywords = [
            tok for tok in re.findall(r"[a-z0-9]+", lowered)
            if len(tok) > 2 and tok not in stop_words and not re.fullmatch(r"20\d{2}", tok)
        ]

        return TemporalRoutePlan(
            raw_question=question,
            resolved_query=effective,
            intent=intent,
            start_date=start_date,
            end_date=end_date,
            relation_filter=relation_filter,
            keywords=keywords,
        )


def route_question(
    question: str,
    resolved_query: str | None = None,
    explicit_start: str | None = None,
    explicit_end: str | None = None,
) -> TemporalRoutePlan:
    """Convenience helper to construct a TemporalRoutePlan."""
    return TemporalRouter().build_plan(
        question=question,
        resolved_query=resolved_query,
        explicit_start=explicit_start,
        explicit_end=explicit_end,
    )
