"""Unit tests for Week 3 Temporal Router & Natural-Language-to-Cypher plans."""

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.rag.temporal_router import extract_temporal_bounds, route_question  # noqa: E402


class TestTemporalRouter(unittest.TestCase):
    def test_extracts_month_and_quarter_bounds(self):
        self.assertEqual(extract_temporal_bounds("What happened in May 2023?"), ("2023-05-01", "2023-05-31"))
        self.assertEqual(extract_temporal_bounds("Summarize Q1 2023 decisions"), ("2023-01-01", "2023-03-31"))
        self.assertEqual(extract_temporal_bounds("Why did we switch in 2023?"), ("2023-01-01", "2023-12-31"))

    def test_routes_concern_and_migration_intents(self):
        concern_plan = route_question("What security concerns did Neha raise in February 2023?")
        self.assertEqual(concern_plan.intent, "concern_audit")
        self.assertEqual(concern_plan.relation_filter, "ARGUED_AGAINST")
        self.assertEqual(concern_plan.start_date, "2023-02-01")
        self.assertIn("neha", concern_plan.keywords)

        migration_plan = route_question("Why did we switch from AWS to GCP in 2023?")
        self.assertEqual(migration_plan.intent, "migration_analysis")
        self.assertIn("aws", migration_plan.keywords)
        self.assertIn("gcp", migration_plan.keywords)


if __name__ == "__main__":
    unittest.main()
