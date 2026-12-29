"""Chat and translation schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatQuery(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    lang: Literal["hi", "en"] = "hi"


class TranslateQuery(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    target_lang: Literal["hi", "en"] = "hi"
