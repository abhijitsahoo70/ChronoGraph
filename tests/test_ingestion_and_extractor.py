"""Unit tests for ChronoGraph Week 1 ingestion DAG, triple extraction, and Q&A."""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dags.chronograph_ingestion_dag import load_normalized_sources, run_ingestion_pipeline  # noqa: E402
from backend.main import answer_forensics_question  # noqa: E402


class TestChronoGraphDay1(unittest.TestCase):
    def test_ingestion_loads_all_sources_chronologically(self):
        records = load_normalized_sources()
        self.assertEqual(len(records), 18)
        timestamps = [r["timestamp"] for r in records]
        self.assertEqual(timestamps, sorted(timestamps))

    def test_temporal_triple_extraction_and_stance_classification(self):
        summary = run_ingestion_pipeline()
        triples = summary["triples"]
        self.assertGreater(len(triples), 15)

        neha_concerns = [
            t for t in triples
            if t["source"] == "Neha Kulkarni" and t["relation"] == "ARGUED_AGAINST"
        ]
        self.assertTrue(len(neha_concerns) >= 1, "Expected Neha Kulkarni SOC2 delay concern edge")

        rohan_advocacy = [
            t for t in triples
            if t["source"] == "Rohan Mehta" and t["relation"] == "ADVOCATED_FOR" and t["target"] == "GCP GKE"
        ]
        self.assertTrue(len(rohan_advocacy) >= 1, "Expected Rohan Mehta GCP GKE advocacy edge")

    def test_forensics_question_returns_cited_chronological_report(self):
        summary = run_ingestion_pipeline()
        result = answer_forensics_question(
            "Why did we switch from AWS to GCP in 2023?",
            summary,
        )
        self.assertGreater(len(result["citations"]), 0)
        citation_timestamps = [c["timestamp"] for c in result["citations"]]
        self.assertEqual(citation_timestamps, sorted(citation_timestamps))
        self.assertIn("SLACK-2023-001", [c["source_id"] for c in result["citations"]])


if __name__ == "__main__":
    unittest.main()
