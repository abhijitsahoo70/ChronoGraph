"""Unit & Integration tests for Stage 1 FastAPI server, governance & custom live ingestion."""

import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.main import app  # noqa: E402


class TestFastAPIStage1(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        # Always restore clean demo baseline after custom ingestion tests
        self.client.post("/api/ingest")

    def test_health_and_system_status_do_not_expose_secrets(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        h_json = health.json()
        self.assertEqual(h_json["status"], "healthy")
        self.assertEqual(h_json["data_origins"]["demo_records"], 18)

        status = self.client.get("/api/system/status")
        self.assertEqual(status.status_code, 200)
        body_text = status.text.lower()
        self.assertNotIn("api_key", body_text)
        self.assertNotIn("password", body_text)
        self.assertIn(status.json()["reasoning_mode"], ("langchain_llm", "deterministic_cypher"))

    def test_live_custom_ingestion_distinguishes_real_from_demo_records(self):
        resp = self.client.post(
            "/api/ingest/records",
            json={
                "replace_demo": False,
                "records": [
                    {
                        "id": "SLACK-LIVE-901",
                        "source_kind": "slack",
                        "author": "Abhijit Sahoo",
                        "timestamp": "2024-01-15T10:00:00Z",
                        "location": "#architecture",
                        "content": "We evaluated Redis caching latency vs PostgreSQL materialized views for telemetry.",
                    }
                ],
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["data_origin"], "live_ingested")
        self.assertEqual(data["data_origins"]["demo_records"], 18)
        self.assertEqual(data["data_origins"]["live_records"], 1)

        live_sources = self.client.get("/api/sources?origin=live_ingested").json()
        self.assertEqual(live_sources["count"], 1)
        self.assertEqual(live_sources["records"][0]["id"], "SLACK-LIVE-901")

    def test_ask_endpoint_returns_subgraph_and_reasoning_mode(self):
        res = self.client.post(
            "/api/ask",
            json={"question": "Why did we switch from AWS to GCP in 2023?", "session_id": "s1-test"},
        )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertIn("reasoning_mode", payload)
        self.assertGreater(len(payload["citations"]), 0)
        self.assertEqual(payload["citations"][0]["data_origin"], "demo")


if __name__ == "__main__":
    unittest.main()
