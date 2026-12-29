"""Citizen profile schemas."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class Profile(BaseModel):
    group: Optional[Literal["student", "family", "farmer", "senior", "citizen"]] = None
    domicile: Optional[Literal["rajasthan", "other"]] = None
    course: Optional[Literal["school", "btech", "degree", "other"]] = None
    income: Optional[int] = Field(None, ge=0)
    marks: Optional[float] = Field(None, ge=0, le=100)
    age: Optional[int] = Field(None, ge=0, le=130)
    gender: Optional[Literal["female", "male", "other"]] = None
    category: Optional[Literal["general", "obc", "sc", "st", "ews", "minority"]] = None
    occupation: Optional[str] = Field(None, max_length=60)
    is_disabled: Optional[bool] = None
    land_acres: Optional[float] = Field(None, ge=0)
