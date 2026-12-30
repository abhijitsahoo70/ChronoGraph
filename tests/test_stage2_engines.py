"""Unit & API integration tests for Stage 2 intelligence engines."""

import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.main import app  # noqa: E402


class TestStage2IntelligenceEngines(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_time_travel_compare_computes_snapshot_diff_and_stance_shifts(self):
        res = self.client.get("/api/timetravel/compare?date_a=2023-03-31&date_b=2023-06-30")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertLess(data["snapshot_a"]["edge_count"], data["snapshot_b"]["edge_count"])
        self.assertGreater(len(data["diff"]["added_edges"]), 0)
        self.assertIn("stance_shifts", data["diff"])
        self.assertTrue(len(data["diff"]["stance_shifts"]) >= 1)

    def test_decision_evolution_tracker_builds_lifecycle_stages(self):
        res = self.client.get("/api/decisions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["decision_count"], 2)
        first = data["decisions"][0]
        self.assertIn("proposals", first["stages"])
        self.assertIn("opposing_arguments", first["stages"])
        self.assertIn("executions", first["stages"])
        self.assertGreater(len(first["stages"]["proposals"]), 0)

    def test_contradiction_detector_flags_conflicts_and_stance_reversals(self):
        res = self.client.get("/api/contradictions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreater(data["total_contradictions"], 0)
        kinds = {c["kind"] for c in data["contradictions"]}
        self.assertIn("cross_engineer_conflict", kinds)
        self.assertIn("temporal_stance_reversal", kinds)

    def test_historical_analytics_returns_velocity_and_contention(self):
        res = self.client.get("/api/analytics")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["overview"]["total_records"], 18)
        self.assertGreater(len(data["monthly_velocity"]), 0)
        self.assertGreater(len(data["engineer_metrics"]), 0)
        self.assertGreater(len(data["technology_contention"]), 0)


if __name__ == "__main__":
    unittest.main()
