"""
Conversational Follow-up Context Manager (Week 4 Deliverable).

Maintains session-scoped turn history so follow-up questions like:
  - "What concerns did Neha raise about that?"
  - "Which PR implemented it?"
preserve entity and timeframe context from previous graph turns.
"""

from __future__ import annotations

import re
from collections import defaultdict

FOLLOWUP_TRIGGERS = (
    "it", "that", "those", "them", "this", "then", "after", "follow up", "more", "what about", "who else"
)


class ConversationMemory:
    """Tracks multi-turn forensics context per chat session."""

    def __init__(self, max_turns: int = 10) -> None:
        self.max_turns = max_turns
        self._sessions: dict[str, list[dict]] = defaultdict(list)

    def resolve_query(self, session_id: str, question: str) -> tuple[str, dict | None]:
        """Expands anaphoric follow-up questions using prior session entities & timeframe."""
        history = self._sessions.get(session_id or "default", [])
        if not history:
            return question, None

        lowered = question.lower()
        needs_context = any(re.search(rf"\b{re.escape(marker)}\b", lowered) for marker in FOLLOWUP_TRIGGERS)
        if not needs_context:
            return question, None

        last_turn = history[-1]
        prior_entities = last_turn.get("entities", [])[:4]
        if not prior_entities:
            return question, None

        augmented = f"{question} (context: {' '.join(prior_entities)})"
        return augmented, {
            "carried_entities": prior_entities,
            "previous_question": last_turn.get("question", ""),
        }

    def record_turn(
        self,
        session_id: str,
        question: str,
        answer: str,
        nodes: list[dict],
        citations: list[dict],
    ) -> None:
        key = session_id or "default"
        entities = [n["label"] for n in nodes[:6] if "label" in n]
        self._sessions[key].append(
            {
                "question": question,
                "answer_preview": answer[:180],
                "entities": entities,
                "citations": [c["source_id"] for c in citations[:6]],
            }
        )
        if len(self._sessions[key]) > self.max_turns:
            self._sessions[key] = self._sessions[key][-self.max_turns :]

    def get_history(self, session_id: str) -> list[dict]:
        return list(self._sessions.get(session_id or "default", []))

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id or "default", None)
