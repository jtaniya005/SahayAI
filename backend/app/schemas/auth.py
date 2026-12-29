"""Authentication request schemas."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class RegisterBody(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=3, max_length=180)
    password: str = Field(..., min_length=6, max_length=128)
    group: Optional[Literal["student", "family", "farmer", "senior", "citizen"]] = "student"


class LoginBody(BaseModel):
    email: str = Field(..., min_length=3, max_length=180)
    password: str = Field(..., min_length=1, max_length=128)
