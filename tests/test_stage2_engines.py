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
        self.assertIn("by_technology", data)
        total_from_buckets = sum(b["total"] for b in data["by_technology"].values())
        self.assertEqual(total_from_buckets, data["total_contradictions"])

    def test_contradiction_detector_filters_by_technology_and_status(self):
        all_data = self.client.get("/api/contradictions").json()
        first_tech = all_data["contradictions"][0]["technology"]

        tech_res = self.client.get(f"/api/contradictions?technology={first_tech}")
        self.assertEqual(tech_res.status_code, 200)
        tech_data = tech_res.json()
        self.assertGreater(tech_data["total_contradictions"], 0)
        self.assertTrue(all(c["technology"] == first_tech for c in tech_data["contradictions"]))

        resolved_res = self.client.get("/api/contradictions?status=resolved")
        self.assertEqual(resolved_res.status_code, 200)
        resolved_data = resolved_res.json()
        self.assertEqual(resolved_data["open_conflicts"], 0)
        self.assertTrue(all(c["status"] == "resolved" for c in resolved_data["contradictions"]))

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
