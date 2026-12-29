"""User checklist and preference schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChecklistItemBody(BaseModel):
    doc_key: str = Field(..., min_length=1, max_length=250)
    label: str = Field("", max_length=250)
    scheme_id: str = Field("", max_length=100)
    checked: bool = True
