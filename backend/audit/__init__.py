"""Graph Audit, Extraction Accuracy & Contradiction Detection Package."""

from .graph_audit import run_graph_audit, verify_extraction_grounding

__all__ = ["run_graph_audit", "verify_extraction_grounding"]

try:
    from .contradiction_detector import detect_contradictions

    __all__.append("detect_contradictions")
except ImportError:
    detect_contradictions = None
