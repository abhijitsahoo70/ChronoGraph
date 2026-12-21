"""Unit tests for Week 2 TemporalGraphStore, timestamp validation, and Cypher query engine."""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.graph.temporal_store import TemporalGraphStore, validate_iso_timestamp  # noqa: E402
from backend.main import answer_forensics_question  # noqa: E402
from dags.chronograph_ingestion_dag import run_ingestion_pipeline  # noqa: E402


class TestTemporalGraphStore(unittest.TestCase):
    def setUp(self):
        self.pipeline = run_ingestion_pipeline()
        self.store = TemporalGraphStore()
        self.stats = self.store.ingest_triples(self.pipeline["triples"])

    def test_strict_timestamp_validation_rejects_missing_or_invalid(self):
        with self.assertRaises(ValueError):
            validate_iso_timestamp("")
        with self.assertRaises(ValueError):
            validate_iso_timestamp("not-a-timestamp")

        bad_store = TemporalGraphStore()
        with self.assertRaises(ValueError):
            bad_store.ingest_triples([
                {
                    "source": "Rohan Mehta",
                    "relation": "ADVOCATED_FOR",
                    "target": "GCP GKE",
                    "timestamp": "invalid-date",
                }
            ])

    def test_graph_indexes_all_nodes_and_chronological_edges(self):
        self.assertGreater(self.stats["node_count"], 10)
        self.assertEqual(self.stats["edge_count"], len(self.pipeline["triples"]))
        edge_timestamps = [e["timestamp"] for e in self.store.edges]
        self.assertEqual(edge_timestamps, sorted(edge_timestamps))

    def test_temporal_date_window_filtering_and_cypher_preview(self):
        q1_subgraph = self.store.query_subgraph(
            question="GCP migration",
            start_date="2023-02-01",
            end_date="2023-03-31",
        )
        self.assertTrue(len(q1_subgraph["edges"]) > 0)
        for edge in q1_subgraph["edges"]:
            self.assertLessEqual(edge["timestamp"][:10], "2023-03-31")
            self.assertGreaterEqual(edge["timestamp"][:10], "2023-02-01")
        self.assertIn("ORDER BY r.timestamp ASC", q1_subgraph["cypher"])

    def test_cypher_ingest_generation_and_ask_subgraph_payload(self):
        cypher_stmts = self.store.generate_cypher_ingest()
        self.assertEqual(len(cypher_stmts), self.stats["edge_count"])
        self.assertIn("datetime(", cypher_stmts[0])

        response = answer_forensics_question(
            "Why did we switch from AWS to GCP?",
            self.pipeline,
            self.store,
        )
        self.assertIn("subgraph", response)
        self.assertGreater(len(response["subgraph"]["nodes"]), 0)
        self.assertGreater(len(response["subgraph"]["edges"]), 0)


if __name__ == "__main__":
    unittest.main()
