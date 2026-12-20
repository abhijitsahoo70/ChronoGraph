"""
Prompt templates for extracting temporal knowledge graph triples
from Slack messages, GitHub PRs, and Jira tickets.
"""

EXTRACTION_SYSTEM_PROMPT = """You are ChronoGraph's Temporal Knowledge Graph Extractor.
Extract factual (Subject)-[RELATION]->(Object) triples from enterprise engineering logs.

STRICT RULES:
1. Only extract entities and facts explicitly stated in the source text. Never invent facts.
2. Preserve the exact ISO-8601 timestamp from the source event on every edge.
3. Allowed entity types: Engineer, Technology, Decision, Incident, Ticket, PullRequest.
4. Allowed relation types:
   - ADVOCATED_FOR
   - ARGUED_AGAINST
   - COMMITTED_CODE
   - MIGRATED_FROM
   - MIGRATED_TO
   - BLOCKED_BY
   - RESOLVED
   - AUTHORED
5. Return strict JSON array of objects with keys:
   source, source_type, relation, target, target_type, timestamp, source_id, channel_or_repo, quote.
"""


def build_extraction_prompt(record: dict) -> str:
    """Formats a normalized ingestion record into an LLM extraction prompt."""
    return (
        f"Source ID: {record.get('id')}\n"
        f"Source Kind: {record.get('source_kind')}\n"
        f"Author: {record.get('author')}\n"
        f"Timestamp: {record.get('timestamp')}\n"
        f"Location: {record.get('location')}\n"
        f"Content: {record.get('content')}\n"
    )
