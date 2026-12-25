"""Pydantic v2 request and response schemas for ChronoGraph FastAPI endpoints."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator

from backend.graph.temporal_store import validate_iso_timestamp


class IngestRecordInput(BaseModel):
    id: str = Field(..., min_length=2, max_length=64, description="Unique record ID (e.g. SLACK-LIVE-01)")
    source_kind: Literal["slack", "github_pr", "jira", "custom"] = "slack"
    author: str = Field(..., min_length=1, max_length=120)
    timestamp: str = Field(..., description="Strict ISO-8601 timestamp (e.g. 2024-01-15T10:30:00Z)")
    location: str = Field(default="#engineering", max_length=120)
    content: str = Field(..., min_length=5, max_length=5000)
    related_technologies: list[str] = Field(default_factory=list)
    status: str = Field(default="Done", max_length=40)

    @field_validator("timestamp")
    @classmethod
    def check_timestamp(cls, value: str) -> str:
        return validate_iso_timestamp(value)


class CustomIngestRequest(BaseModel):
    records: list[IngestRecordInput] = Field(..., min_length=1, max_length=100)
    replace_demo: bool = Field(
        default=False,
        description="If true, clears preloaded demo dataset and indexes only submitted live records.",
    )


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    session_id: str = Field(default="default", max_length=80)
    start_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class ResetChatRequest(BaseModel):
    session_id: str = Field(default="default", max_length=80)
