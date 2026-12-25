"""
Secure configuration loader for ChronoGraph.
Reads settings from environment variables / optional .env file and never exposes secret values.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    _ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
    if _ENV_PATH.exists():
        load_dotenv(_ENV_PATH)
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    port: int = int(os.getenv("CHRONOGRAPH_PORT", "8000"))
    llm_provider: str = os.getenv("LLM_PROVIDER", "none").strip().lower() or "none"
    llm_model: str = os.getenv("CHRONOGRAPH_LLM_MODEL", "gpt-4o-mini").strip()
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
    neo4j_uri: str = os.getenv("NEO4J_URI", "").strip()
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j").strip()
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "").strip()

    @property
    def llm_configured(self) -> bool:
        if self.llm_provider == "openai":
            return bool(self.openai_api_key)
        if self.llm_provider == "groq":
            return bool(self.groq_api_key)
        if self.llm_provider == "ollama":
            return bool(self.ollama_base_url)
        return bool(self.openai_api_key or self.groq_api_key)

    @property
    def neo4j_configured(self) -> bool:
        return bool(self.neo4j_uri and self.neo4j_user and self.neo4j_password)

    def get_public_status(self) -> dict:
        """Returns non-sensitive runtime status safe for API responses and frontend display."""
        masked_uri = None
        if self.neo4j_uri:
            masked_uri = self.neo4j_uri.split("@")[-1]
        return {
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "llm_configured": self.llm_configured,
            "reasoning_mode": "langchain_llm" if self.llm_configured else "deterministic_cypher",
            "neo4j_configured": self.neo4j_configured,
            "neo4j_host": masked_uri,
        }


def get_settings() -> Settings:
    return Settings()
