"""
LangChain Temporal GraphRAG Reasoning Engine (Stage 3 Deliverable).

Uses LangChain ChatPromptTemplate pipelines when an LLM provider is configured
(OpenAI, Groq, or Ollama), and transparently executes deterministic Cypher-grounded
chronological synthesis when running without external LLM credentials.
Never fabricates fake AI output or exposes API keys.
"""

from __future__ import annotations

from backend.config import Settings, get_settings
from backend.rag.temporal_router import TemporalRoutePlan

try:
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate

    LANGCHAIN_CORE_AVAILABLE = True
except ImportError:  # pragma: no cover
    ChatPromptTemplate = None
    StrOutputParser = None
    LANGCHAIN_CORE_AVAILABLE = False

FORENSIC_SYSTEM_PROMPT = """You are ChronoGraph, an Enterprise Historical Forensics Engine.
Answer ONLY using the chronological knowledge graph edges and primary-source citations provided below.

RULES:
1. Present events strictly in chronological order using exact dates (YYYY-MM-DD).
2. Explicitly cite every claim with its primary source ID in brackets (e.g., [SLACK-2023-001], [PR-118], [JIRA-412]).
3. Highlight proposals, supporting engineers, opposing concerns/contradictions, and final implementation outcomes.
4. Never invent engineers, dates, metrics, or events not present in the retrieved subgraph.
"""


def format_subgraph_context(edges: list[dict], contradictions: list[dict] | None = None) -> str:
    """Formats retrieved temporal edges and detected contradictions for LLM prompting."""
    edge_lines = [
        f"- [{e['timestamp'][:10]}] ({e['source']}) -[{e['relation']}]-> ({e['target']}) "
        f"[source={e['source_id']}] :: \"{e['quote']}\""
        for e in edges
    ]
    contradiction_lines = [
        f"- [{c['severity'].upper()} / {c['status']}] {c['summary']}"
        for c in (contradictions or [])
    ]
    return (
        "RETRIEVED TEMPORAL EDGES:\n"
        + ("\n".join(edge_lines) if edge_lines else "None")
        + "\n\nDETECTED CONTRADICTIONS IN SUBGRAPH:\n"
        + ("\n".join(contradiction_lines) if contradiction_lines else "None")
    )


def _deterministic_chronological_synthesis(
    question: str,
    plan: TemporalRoutePlan,
    edges: list[dict],
    contradictions: list[dict],
) -> str:
    """Synthesizes a structured chronological forensic narrative directly from graph topology."""
    if not edges:
        return (
            f"No temporal graph edges matched \"{question}\" "
            f"within window {plan.start_date or 'start'}..{plan.end_date or 'latest'}."
        )

    seen_events: set[tuple[str, str]] = set()
    chronological_bullets: list[str] = []
    for edge in edges:
        key = (edge["source_id"], edge["target"])
        if key in seen_events:
            continue
        seen_events.add(key)
        verb = edge["relation"].replace("_", " ").lower()
        chronological_bullets.append(
            f"• [{edge['timestamp'][:10]}] **{edge['source']}** {verb} **{edge['target']}** — "
            f"\"{edge['quote']}\" [{edge['source_id']}]"
        )

    contradiction_section = ""
    if contradictions:
        contra_lines = [f"• [{c['id']}] {c['summary']} (Status: {c['status']})" for c in contradictions[:4]]
        contradiction_section = "\n\nConflicting Signals & Resolution:\n" + "\n".join(contra_lines)

    return (
        f"Temporal GraphRAG Synthesis ({plan.intent.replace('_', ' ').title()}):\n\n"
        + "\n".join(chronological_bullets)
        + contradiction_section
    )


class TemporalGraphRAGEngine:
    """Coordinates LangChain LLM synthesis with deterministic Cypher fallback."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _build_chat_model(self):
        provider = self.settings.llm_provider
        if provider == "openai" and self.settings.openai_api_key:
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                model=self.settings.llm_model or "gpt-4o-mini",
                temperature=0,
                api_key=self.settings.openai_api_key,
            )
        if provider == "groq" and self.settings.groq_api_key:
            from langchain_groq import ChatGroq

            return ChatGroq(
                model=self.settings.llm_model or "llama-3.3-70b-versatile",
                temperature=0,
                api_key=self.settings.groq_api_key,
            )
        if provider == "ollama" and self.settings.ollama_base_url:
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                model=self.settings.llm_model or "llama3",
                temperature=0,
                base_url=f"{self.settings.ollama_base_url.rstrip('/')}/v1",
                api_key="ollama",
            )
        return None

    def synthesize(
        self,
        question: str,
        plan: TemporalRoutePlan,
        edges: list[dict],
        contradictions: list[dict] | None = None,
    ) -> dict:
        """Synthesizes a chronologically grounded forensic report and reports exact reasoning mode."""
        contradictions = contradictions or []
        context_block = format_subgraph_context(edges, contradictions)
        steps = [
            f"Temporal Router: intent={plan.intent}, window={plan.start_date or 'ALL'}..{plan.end_date or 'ALL'}",
            f"Cypher Retrieval: matched {len(edges)} chronological edge(s)",
            f"Contradiction Cross-Check: identified {len(contradictions)} conflict(s)/shift(s)",
        ]

        llm = None
        if LANGCHAIN_CORE_AVAILABLE and self.settings.llm_configured:
            try:
                llm = self._build_chat_model()
            except Exception:
                llm = None

        if llm is not None and ChatPromptTemplate is not None and StrOutputParser is not None:
            try:
                prompt = ChatPromptTemplate.from_messages(
                    [
                        ("system", FORENSIC_SYSTEM_PROMPT),
                        ("human", "Question: {question}\n\n{context}"),
                    ]
                )
                chain = prompt | llm | StrOutputParser()
                answer = chain.invoke({"question": question, "context": context_block})
                steps.append(
                    f"LangChain Synthesis: generated response via {self.settings.llm_provider}/{self.settings.llm_model}"
                )
                return {
                    "answer": answer.strip(),
                    "reasoning_mode": "langchain_llm",
                    "reasoning_steps": steps,
                    "llm_provider": self.settings.llm_provider,
                }
            except Exception as exc:
                steps.append(f"LLM invocation failed cleanly ({type(exc).__name__}); using deterministic graph synthesis")

        answer = _deterministic_chronological_synthesis(
            question=question,
            plan=plan,
            edges=edges,
            contradictions=contradictions,
        )
        steps.append("Deterministic Graph Synthesis: constructed chronological narrative from Cypher subgraph")
        return {
            "answer": answer,
            "reasoning_mode": "deterministic_cypher",
            "reasoning_steps": steps,
            "llm_provider": "none",
        }
