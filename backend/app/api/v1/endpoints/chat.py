"""Grounded AI chat, translation, and voice transcription endpoints."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.api.deps import get_optional_user, require_user
from app.core import config
from app.db import database as db
from app.schemas.chat import ChatQuery, TranslateQuery
from app.services.chat import answer_grounded_chat
from app.services.exams import get_all_published_exams
from app.services.schemes import get_all_published_schemes
from app.services.translation import translate_text

router = APIRouter(tags=["AI Assistant & Voice"])


@router.post("/chat")
def grounded_chat(payload: ChatQuery, user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    schemes = get_all_published_schemes()
    exams = get_all_published_exams()
    reply = answer_grounded_chat(payload.question, payload.lang, schemes, exams=exams)

    if user:
        now = db.utc_now()
        with db.get_conn() as conn:
            conn.execute(
                """
                INSERT INTO chat_history (id, user_id, role, status, content, citations_json, limitation, provider, lang, created_at)
                VALUES (?, ?, 'user', '', ?, '[]', '', '', ?, ?)
                """,
                (db.new_id("msg"), user["id"], payload.question, payload.lang, now),
            )
            conn.execute(
                """
                INSERT INTO chat_history (id, user_id, role, status, content, citations_json, limitation, provider, lang, created_at)
                VALUES (?, ?, 'ai', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    db.new_id("msg"),
                    user["id"],
                    reply.get("status", ""),
                    reply.get("answer", ""),
                    json.dumps(reply.get("citations", []), ensure_ascii=False),
                    reply.get("limitation", ""),
                    reply.get("provider", "local"),
                    payload.lang,
                    now,
                ),
            )
    return reply


@router.get("/chat/history")
def get_chat_history(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_history WHERE user_id = ? ORDER BY created_at ASC LIMIT 60",
            (user["id"],),
        ).fetchall()
    out = []
    for r in rows:
        if r["role"] == "user":
            out.append({"role": "user", "text": r["content"], "created_at": r["created_at"]})
        else:
            out.append(
                {
                    "role": "ai",
                    "status": r["status"],
                    "answer": r["content"],
                    "citations": json.loads(r["citations_json"] or "[]"),
                    "limitation": r["limitation"] or "",
                    "provider": r["provider"] or "local",
                    "created_at": r["created_at"],
                }
            )
    return out


@router.delete("/chat/history")
def clear_chat_history(user: Dict[str, Any] = Depends(require_user)):
    with db.get_conn() as conn:
        conn.execute("DELETE FROM chat_history WHERE user_id = ?", (user["id"],))
    return {"ok": True}


@router.post("/translate")
def translate(body: TranslateQuery):
    return translate_text(body.text, body.target_lang)


@router.post("/voice/transcribe")
async def voice_transcribe(file: UploadFile = File(...)):
    """Hook for Whisper / Sarvam STT when keys are placed in backend/.env."""
    if not (config.SARVAM_API_KEY or config.OPENAI_API_KEY or config.GROQ_API_KEY):
        return JSONResponse(
            status_code=503,
            content={
                "status": "needs_key",
                "required_keys": ["SARVAM_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"],
                "message": "Add SARVAM_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY in backend/.env for server-side voice transcription. Browser microphone dictation works without keys.",
            },
        )
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio file too large (max 10MB).")

    if config.GROQ_API_KEY or config.OPENAI_API_KEY:
        is_groq = bool(config.GROQ_API_KEY)
        url = (
            "https://api.groq.com/openai/v1/audio/transcriptions"
            if is_groq
            else "https://api.openai.com/v1/audio/transcriptions"
        )
        key = config.GROQ_API_KEY if is_groq else config.OPENAI_API_KEY
        model = "whisper-large-v3-turbo" if is_groq else "whisper-1"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}"},
                    data={"model": model},
                    files={
                        "file": (
                            file.filename or "audio.webm",
                            content,
                            file.content_type or "audio/webm",
                        )
                    },
                )
                res.raise_for_status()
                return {
                    "status": "ok",
                    "provider": "groq" if is_groq else "openai",
                    "text": res.json().get("text", ""),
                }
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Transcription failed: {exc}")

    return JSONResponse(
        status_code=503,
        content={
            "status": "needs_key",
            "message": "Sarvam STT integration ready — configure GROQ_API_KEY or OPENAI_API_KEY for immediate Whisper transcription.",
        },
    )
