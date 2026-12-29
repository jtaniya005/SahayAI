"""Authenticated user history, bookmarks, and document checklist endpoints."""

from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.api.deps import require_user
from app.db import database as db
from app.schemas.user_data import ChecklistItemBody

router = APIRouter(tags=["User Data"])


@router.get("/history")
def get_history(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM check_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 20",
            (user["id"],),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "profile": json.loads(r["profile_json"]),
            "likely_count": r["likely_count"],
            "need_info_count": r["need_info_count"],
            "unlikely_count": r["unlikely_count"],
            "total_count": r["total_count"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@router.get("/bookmarks")
def list_bookmarks(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT scheme_id, created_at FROM bookmarks WHERE user_id = ? ORDER BY created_at DESC",
            (user["id"],),
        ).fetchall()
    return [{"scheme_id": r["scheme_id"], "created_at": r["created_at"]} for r in rows]


@router.post("/bookmarks/{scheme_id}")
def toggle_bookmark(scheme_id: str, user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        existing = conn.execute(
            "SELECT 1 FROM bookmarks WHERE user_id = ? AND scheme_id = ?",
            (user["id"], scheme_id),
        ).fetchone()
        if existing:
            conn.execute(
                "DELETE FROM bookmarks WHERE user_id = ? AND scheme_id = ?",
                (user["id"], scheme_id),
            )
            return {"scheme_id": scheme_id, "bookmarked": False}
        conn.execute(
            "INSERT INTO bookmarks (user_id, scheme_id, created_at) VALUES (?, ?, ?)",
            (user["id"], scheme_id, db.utc_now()),
        )
    return {"scheme_id": scheme_id, "bookmarked": True}


@router.get("/checklist")
def get_checklist(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT doc_key, label, scheme_id, checked, updated_at FROM user_checklists WHERE user_id = ? ORDER BY updated_at DESC",
            (user["id"],),
        ).fetchall()
    return [
        {
            "doc_key": r["doc_key"],
            "label": r["label"],
            "scheme_id": r["scheme_id"],
            "checked": bool(r["checked"]),
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]


@router.put("/checklist")
def save_checklist_item(body: ChecklistItemBody, user: Dict[str, Any] = Depends(require_user)):
    now = db.utc_now()
    with db.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_checklists (user_id, doc_key, label, scheme_id, checked, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, doc_key) DO UPDATE SET
                label = excluded.label,
                scheme_id = excluded.scheme_id,
                checked = excluded.checked,
                updated_at = excluded.updated_at
            """,
            (user["id"], body.doc_key, body.label, body.scheme_id, int(body.checked), now),
        )
    return {"ok": True, "doc_key": body.doc_key, "checked": body.checked}


@router.delete("/checklist")
def clear_checklist(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        conn.execute("DELETE FROM user_checklists WHERE user_id = ?", (user["id"],))
    return {"ok": True}
