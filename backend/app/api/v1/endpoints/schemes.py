"""Public schemes catalogue and deterministic eligibility check endpoints."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_optional_user
from app.db import database as db
from app.schemas.profile import Profile
from app.services.eligibility import evaluate
from app.services.schemes import get_all_published_schemes

router = APIRouter(tags=["Schemes & Eligibility"])


@router.get("/schemes")
def list_schemes(
    category: Optional[str] = None,
    group: Optional[str] = None,
    q: Optional[str] = None,
):
    items = get_all_published_schemes()
    if category and category != "all":
        items = [s for s in items if s.get("category") == category]
    if group and group not in {"all", "citizen"}:
        items = [s for s in items if group in s.get("groups", ["citizen"])]
    if q and q.strip():
        needle = q.strip().lower()
        items = [
            s
            for s in items
            if needle
            in " ".join(
                [
                    s.get("name", {}).get("hi", ""),
                    s.get("name", {}).get("en", ""),
                    s.get("department", {}).get("hi", ""),
                    s.get("department", {}).get("en", ""),
                    s.get("summary", {}).get("hi", ""),
                    s.get("summary", {}).get("en", ""),
                ]
            ).lower()
        ]
    return items


@router.get("/schemes/{scheme_id}")
def get_scheme(scheme_id: str):
    for s in get_all_published_schemes():
        if s["id"] == scheme_id:
            return s
    raise HTTPException(status_code=404, detail="Scheme not found")


@router.post("/eligibility/check")
def check_eligibility(profile: Profile, user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    order = {"likely": 0, "need_info": 1, "unlikely": 2}
    data = profile.model_dump()
    group = data.get("group")
    schemes = get_all_published_schemes()
    results = [evaluate(s, data) for s in schemes]
    if group and group != "citizen":
        relevant = [r for r in results if group in r.get("groups", [])]
        if relevant:
            results = relevant
    sorted_results = sorted(
        results,
        key=lambda r: (order[r["result"]], -r.get("match_score", 0)),
    )

    if user:
        likely_c = sum(1 for r in sorted_results if r["result"] == "likely")
        need_c = sum(1 for r in sorted_results if r["result"] == "need_info")
        unlikely_c = sum(1 for r in sorted_results if r["result"] == "unlikely")
        with db.get_conn() as conn:
            conn.execute(
                """
                INSERT INTO check_history
                (id, user_id, profile_json, likely_count, need_info_count, unlikely_count, total_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    db.new_id("chk"),
                    user["id"],
                    json.dumps({k: v for k, v in data.items() if v is not None}, ensure_ascii=False),
                    likely_c,
                    need_c,
                    unlikely_c,
                    len(sorted_results),
                    db.utc_now(),
                ),
            )
    return sorted_results
