"""ChronoGraph Temporal RAG Retrieval, Routing, Decisions & LangChain Package."""

from .temporal_router import TemporalRouter, route_question

__all__ = ["TemporalRouter", "route_question"]

try:
    from .community_summarizer import summarize_monthly_communities

    __all__.append("summarize_monthly_communities")
except ImportError:
    summarize_monthly_communities = None

try:
    from .conversation_memory import ConversationMemory

    __all__.append("ConversationMemory")
except ImportError:
    ConversationMemory = None

try:
    from .decision_tracker import build_decision_evolutions

    __all__.append("build_decision_evolutions")
except ImportError:
    build_decision_evolutions = None

try:
    from .langchain_engine import TemporalGraphRAGEngine, format_subgraph_context

    __all__.extend(["TemporalGraphRAGEngine", "format_subgraph_context"])
except ImportError:
    TemporalGraphRAGEngine = None
    format_subgraph_context = None
