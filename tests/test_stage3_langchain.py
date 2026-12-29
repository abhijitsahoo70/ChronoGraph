"""Unit tests for Stage 3 LangChain Temporal GraphRAG Reasoning Engine."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import Settings  # noqa: E402
from backend.main import app  # noqa: E402
from backend.rag.langchain_engine import TemporalGraphRAGEngine, format_subgraph_context  # noqa: E402
from backend.rag.temporal_router import route_question  # noqa: E402


class TestStage3LangChainEngine(unittest.TestCase):
    def test_deterministic_fallback_reports_exact_mode_and_steps(self):
        engine = TemporalGraphRAGEngine(settings=Settings(llm_provider="none", openai_api_key=""))
        plan = route_question("Why did we switch from AWS to GCP in 2023?")
        edges = [
            {
                "source": "Rohan Mehta",
                "relation": "ADVOCATED_FOR",
                "target": "GCP GKE",
                "timestamp": "2023-02-14T10:15:00Z",
                "source_id": "SLACK-2023-001",
                "quote": "AWS EKS egress spiked 42%",
            }
        ]
        res = engine.synthesize("Why did we switch?", plan, edges, contradictions=[])
        self.assertEqual(res["reasoning_mode"], "deterministic_cypher")
        self.assertIn("SLACK-2023-001", res["answer"])
        self.assertEqual(len(res["reasoning_steps"]), 4)

    def test_configured_llm_path_uses_langchain_chain_and_preserves_mode(self):
        from langchain_core.language_models.fake_chat_models import FakeListChatModel

        fake_settings = Settings(llm_provider="openai", openai_api_key="sk-test-fake", llm_model="gpt-4o-mini")
        engine = TemporalGraphRAGEngine(settings=fake_settings)
        engine._build_chat_model = MagicMock(
            return_value=FakeListChatModel(responses=["[2023-02-14] Rohan proposed GCP GKE [SLACK-2023-001]."])
        )
        plan = route_question("Why GCP?")
        edges = [
            {
                "source": "Rohan Mehta",
                "relation": "ADVOCATED_FOR",
                "target": "GCP GKE",
                "timestamp": "2023-02-14T10:15:00Z",
                "source_id": "SLACK-2023-001",
                "quote": "Recommend GCP GKE",
            }
        ]
        res = engine.synthesize("Why GCP?", plan, edges, contradictions=[])
        self.assertEqual(res["reasoning_mode"], "langchain_llm")
        self.assertIn("SLACK-2023-001", res["answer"])
        self.assertEqual(res["llm_provider"], "openai")

    def test_api_ask_includes_reasoning_steps_and_contradictions(self):
        client = TestClient(app)
        resp = client.post("/api/ask", json={"question": "Why did we switch from AWS to GCP in 2023?"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("reasoning_steps", data)
        self.assertGreaterEqual(len(data["reasoning_steps"]), 4)
        self.assertIn("contradictions", data)
        self.assertGreater(len(data["contradictions"]), 0)
        formatted = format_subgraph_context(data["matched_triples"], data["contradictions"])
        self.assertIn("RETRIEVED TEMPORAL EDGES", formatted)


if __name__ == "__main__":
    unittest.main()
