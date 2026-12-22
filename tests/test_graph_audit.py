"""Unit tests for Mid-Review Graph Audit & Anti-Hallucination Accuracy."""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.audit.graph_audit import run_graph_audit, verify_extraction_grounding  # noqa: E402
from backend.graph.temporal_store import TemporalGraphStore  # noqa: E402
from dags.chronograph_ingestion_dag import run_ingestion_pipeline  # noqa: E402


class TestGraphAudit(unittest.TestCase):
    def setUp(self):
        self.pipeline = run_ingestion_pipeline()
        self.store = TemporalGraphStore()
        self.store.ingest_triples(self.pipeline["triples"])

    def test_grounding_achieves_100_percent_precision_with_zero_hallucinations(self):
        audit = run_graph_audit(self.pipeline["records"], self.store)
        self.assertEqual(audit["audit_status"], "PASS")
        self.assertEqual(audit["grounding"]["hallucinated_triples"], 0)
        self.assertEqual(audit["grounding"]["grounding_precision_pct"], 100.0)
        self.assertGreaterEqual(len(audit["cypher_audits"]), 2)

    def test_grounding_detects_hallucinated_ungrounded_edge(self):
        fake_triples = [
            {
                "source": "Fake Engineer",
                "source_type": "Engineer",
                "relation": "ADVOCATED_FOR",
                "target": "Quantum Blockchain",
                "target_type": "Technology",
                "timestamp": "2023-02-14T10:15:00Z",
                "source_id": "SLACK-2023-001",
            }
        ]
        result = verify_extraction_grounding(self.pipeline["records"], fake_triples)
        self.assertEqual(result["hallucinated_triples"], 1)
        self.assertEqual(result["grounding_precision_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
