"""Unit tests for Week 4 Community Summarization and Conversational Follow-up Context."""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.graph.temporal_store import TemporalGraphStore  # noqa: E402
from backend.rag.community_summarizer import summarize_monthly_communities  # noqa: E402
from backend.rag.conversation_memory import ConversationMemory  # noqa: E402
from dags.chronograph_ingestion_dag import run_ingestion_pipeline  # noqa: E402


class TestCommunityAndFollowup(unittest.TestCase):
    def setUp(self):
        self.pipeline = run_ingestion_pipeline()
        self.store = TemporalGraphStore()
        self.store.ingest_triples(self.pipeline["triples"])

    def test_monthly_community_summarization_covers_2023_clusters(self):
        summaries = summarize_monthly_communities(self.store)
        self.assertGreaterEqual(len(summaries), 6)
        months = [s["month"] for s in summaries]
        self.assertEqual(months, sorted(months))
        self.assertIn("2023-02", months)
        self.assertIn("2023-06", months)
        feb = next(s for s in summaries if s["month"] == "2023-02")
        self.assertIn("SLACK-2023-001", feb["citations"])
        self.assertTrue(len(feb["summary"]) > 40)

    def test_conversational_memory_resolves_followup_pronouns(self):
        mem = ConversationMemory()
        mem.record_turn(
            session_id="sess-1",
            question="Why did we switch to GCP GKE?",
            answer="Chronological report...",
            nodes=[{"label": "GCP GKE"}, {"label": "AWS EKS"}, {"label": "Rohan Mehta"}],
            citations=[{"source_id": "SLACK-2023-001"}],
        )
        resolved, ctx = mem.resolve_query("sess-1", "What security concerns did Neha raise about that?")
        self.assertIsNotNone(ctx)
        self.assertIn("GCP GKE", resolved)
        self.assertIn("AWS EKS", ctx["carried_entities"])


if __name__ == "__main__":
    unittest.main()
