"""Public Rajasthan Exams directory and admin management endpoints."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_reviewer
from app.db import database as db
from app.services.exams import get_all_published_exams, validate_exam_payload

router = APIRouter(tags=["Rajasthan Exams"])


@router.get("/exams")
def list_exams(
    category: Optional[str] = None,
    board: Optional[str] = None,
    q: Optional[str] = None,
):
    items = get_all_published_exams()
    if category and category != "all":
        items = [e for e in items if e.get("category") == category]
    if board and board != "all":
        b = board.strip().upper()
        items = [e for e in items if str(e.get("board_code", "")).upper() == b]
    if q and q.strip():
        needle = q.strip().lower()
        items = [
            e
            for e in items
            if needle
            in " ".join(
                [
                    (e.get("name") or {}).get("hi", ""),
                    (e.get("name") or {}).get("en", ""),
                    (e.get("board") or {}).get("hi", ""),
                    (e.get("board") or {}).get("en", ""),
                    e.get("board_code", ""),
                    (e.get("summary") or {}).get("hi", ""),
                    (e.get("summary") or {}).get("en", ""),
                    (e.get("qualification") or {}).get("hi", ""),
                    (e.get("qualification") or {}).get("en", ""),
                ]
            ).lower()
        ]
    return items


@router.get("/exams/{exam_id}")
def get_exam(exam_id: str):
    for e in get_all_published_exams():
        if e["id"] == exam_id:
            return e
    raise HTTPException(status_code=404, detail="Exam not found")


@router.post("/admin/exams", status_code=status.HTTP_201_CREATED)
def upsert_exam_admin(exam: Dict[str, Any], reviewer: Dict[str, Any] = Depends(require_reviewer)):
    ok, errors = validate_exam_payload(exam)
    if not ok:
        raise HTTPException(
            status_code=422, detail={"message": "Invalid exam payload", "errors": errors}
        )
    saved = db.upsert_exam(exam, status="published", reviewed_by=reviewer["email"])
    db.log_audit(
        "exam_published",
        reviewer["email"],
        "exam",
        saved["id"],
        saved.get("name", {}).get("en", saved["id"]),
    )
    return saved


@router.delete("/admin/exams/{exam_id}")
def delete_exam_admin(exam_id: str, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    with db.get_conn() as conn:
        existing = conn.execute("SELECT id FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Exam not found in database registry.")
        conn.execute("DELETE FROM exams WHERE id = ?", (exam_id,))
    db.log_audit("exam_deleted", reviewer["email"], "exam", exam_id, "Removed from exam registry")
    return {"ok": True, "id": exam_id}
