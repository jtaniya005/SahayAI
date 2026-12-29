"""Admin governance and review console schemas."""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field


class SourceCreateBody(BaseModel):
    domain: str = Field(..., min_length=3, max_length=160)
    label: str = Field("", max_length=160)
    method: Literal["manual", "pdf_feed", "official_api", "rss"] = "manual"
    trust_level: Literal["official", "department", "circular"] = "official"


class ProposalCreateBody(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    summary: str = Field(..., min_length=3, max_length=1000)
    source_url: Optional[str] = Field(None, max_length=500)
    raw_text: Optional[str] = Field(None, max_length=30000)
    extracted_scheme: Optional[Dict[str, Any]] = None


class ReviewDecisionBody(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = Field("", max_length=500)
    scheme_override: Optional[Dict[str, Any]] = None


class CircularAskBody(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    doc_id: Optional[str] = Field(None, max_length=100)
    lang: Literal["hi", "en"] = "hi"
