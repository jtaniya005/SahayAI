"""Admin and human-in-the-loop governance endpoints."""

from __future__ import annotations

import json
from typing import Any, Dict
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.deps import require_reviewer
from app.core import config
from app.db import database as db
from app.schemas.admin import (
    CircularAskBody,
    ProposalCreateBody,
    ReviewDecisionBody,
    SourceCreateBody,
)
from app.services import vector_store
from app.services.documents import extract_text_from_upload, propose_scheme_json_from_text
from app.services.llm import generate_llm_text
from app.services.schemes import (
    AUDIT_LOG,
    POLICY_CHANGES,
    SOURCES,
    get_all_published_schemes,
    validate_scheme_payload,
)
from app.services.storage import upload_document

router = APIRouter(prefix="/admin", tags=["Admin & Governance"])


@router.get("/integrations")
def list_integrations():
    """Return safe configured/missing status for every API key slot in backend/.env."""
    return config.get_integrations_status()


@router.get("/sources")
def list_sources():
    with db.get_conn() as conn:
        rows = conn.execute("SELECT * FROM sources ORDER BY created_at DESC").fetchall()
    db_sources = [
        {
            "id": r["id"],
            "domain": r["domain"],
            "label": r["label"],
            "method": r["method"],
            "trust_level": r["trust_level"],
            "status": r["status"],
            "last_checked": r["last_checked"] or "",
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    return list(SOURCES) + db_sources


@router.post("/sources", status_code=status.HTTP_201_CREATED)
def add_source(body: SourceCreateBody, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    raw = body.domain.strip().lower()
    if raw.startswith(("http://", "https://")):
        domain = urlparse(raw).netloc or raw
    else:
        domain = raw.split("/")[0]
    if "." not in domain:
        raise HTTPException(
            status_code=400, detail="Enter a valid official domain (e.g. sje.rajasthan.gov.in)."
        )

    sid = db.new_id("src")
    now = db.utc_now()
    with db.get_conn() as conn:
        exists = conn.execute("SELECT id FROM sources WHERE domain = ?", (domain,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="This domain is already registered.")
        conn.execute(
            """
            INSERT INTO sources (id, domain, label, method, trust_level, status, last_checked, created_at)
            VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (sid, domain, body.label.strip(), body.method, body.trust_level, now[:10], now),
        )
    db.log_audit("source_added", reviewer["email"], "source", sid, domain)
    return {
        "id": sid,
        "domain": domain,
        "label": body.label.strip(),
        "method": body.method,
        "trust_level": body.trust_level,
        "status": "active",
        "last_checked": now[:10],
    }


@router.delete("/sources/{source_id}")
def delete_source(source_id: str, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    with db.get_conn() as conn:
        row = conn.execute("SELECT domain FROM sources WHERE id = ?", (source_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Source not found.")
        conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
    db.log_audit("source_removed", reviewer["email"], "source", source_id, row["domain"])
    return {"ok": True}


@router.get("/policy-changes")
def list_policy_changes():
    with db.get_conn() as conn:
        change_rows = conn.execute(
            "SELECT * FROM policy_changes ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
        audit_rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 100"
        ).fetchall()

    changes = list(POLICY_CHANGES) + [
        {
            "id": r["id"],
            "scheme_id": r["scheme_id"],
            "title": r["title"],
            "summary": r["summary"],
            "source_url": r["source_url"] or "",
            "raw_text": (r["raw_text"] or "")[:2000],
            "extracted_scheme": json.loads(r["extracted_json"]) if r["extracted_json"] else None,
            "status": r["status"],
            "submitted_by": r["submitted_by"] or "",
            "reviewed_by": r["reviewed_by"] or "",
            "review_note": r["review_note"] or "",
            "created_at": r["created_at"],
            "reviewed_at": r["reviewed_at"] or "",
        }
        for r in change_rows
    ]
    audit_log = list(AUDIT_LOG) + [
        {
            "id": r["id"],
            "action": r["action"],
            "entity_type": r["entity_type"],
            "entity_id": r["entity_id"],
            "actor": r["actor"],
            "details": r["details"],
            "time": r["created_at"],
        }
        for r in audit_rows
    ]
    return {"changes": changes, "audit_log": audit_log}


@router.post("/policy-changes", status_code=status.HTTP_201_CREATED)
def create_proposal(body: ProposalCreateBody, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    pid = db.new_id("chg")
    now = db.utc_now()
    extracted = body.extracted_scheme
    llm_note = ""
    if not extracted and body.raw_text:
        candidate, used = propose_scheme_json_from_text(body.raw_text, body.source_url or "")
        if candidate:
            extracted = candidate
            llm_note = f"Extracted by {used}"
        else:
            llm_note = used

    scheme_id = extracted.get("id") if isinstance(extracted, dict) else None
    with db.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO policy_changes
            (id, scheme_id, title, summary, source_url, raw_text, extracted_json, status, submitted_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                pid,
                scheme_id,
                body.title.strip(),
                body.summary.strip(),
                (body.source_url or "").strip(),
                body.raw_text or "",
                json.dumps(extracted, ensure_ascii=False) if extracted else None,
                reviewer["email"],
                now,
            ),
        )
    db.log_audit("proposal_created", reviewer["email"], "policy_change", pid, body.title.strip())
    return {
        "id": pid,
        "status": "pending",
        "title": body.title.strip(),
        "extracted_scheme": extracted,
        "extraction_note": llm_note,
    }


@router.post("/ingest-pdf", status_code=status.HTTP_201_CREATED)
async def ingest_pdf(
    file: UploadFile = File(...),
    title: str = Form(...),
    source_url: str = Form(""),
    reviewer: Dict[str, Any] = Depends(require_reviewer),
):
    content = await file.read()
    if len(content) > 12 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF/document too large (max 12MB).")

    raw_text, extractor = extract_text_from_upload(file.filename or "document.pdf", content)
    extracted, llm_status = (None, "empty_text")
    if raw_text:
        extracted, llm_status = propose_scheme_json_from_text(raw_text, source_url)

    pid = db.new_id("chg")
    now = db.utc_now()
    storage_info = upload_document(
        proposal_id=pid,
        filename=file.filename or "document.pdf",
        content=content,
        content_type=file.content_type or "application/pdf",
    )
    vector_info = vector_store.index_circular(
        doc_id=pid,
        title=title.strip(),
        raw_text=raw_text,
        source_url=source_url.strip(),
    )
    summary = (
        f"Uploaded {file.filename} ({extractor}) — extraction: {llm_status}"
        if raw_text
        else f"Uploaded {file.filename} — text extraction pending OCR key"
    )
    with db.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO policy_changes
            (id, scheme_id, title, summary, source_url, raw_text, extracted_json, status, submitted_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                pid,
                extracted.get("id") if isinstance(extracted, dict) else None,
                title.strip(),
                summary,
                source_url.strip(),
                raw_text[:25000],
                json.dumps(extracted, ensure_ascii=False) if extracted else None,
                reviewer["email"],
                now,
            ),
        )
    db.log_audit("document_ingested", reviewer["email"], "policy_change", pid, summary)
    return {
        "id": pid,
        "status": "pending",
        "extractor": extractor,
        "llm_status": llm_status,
        "extracted_chars": len(raw_text),
        "extracted_scheme": extracted,
        "storage": storage_info,
        "vector_index": vector_info,
    }


@router.post("/policy-changes/{change_id}/review")
def review_proposal(
    change_id: str,
    body: ReviewDecisionBody,
    reviewer: Dict[str, Any] = Depends(require_reviewer),
):
    now = db.utc_now()
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM policy_changes WHERE id = ?", (change_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Policy change proposal not found.")

    if body.decision == "reject":
        with db.get_conn() as conn:
            conn.execute(
                """
                UPDATE policy_changes
                SET status = 'rejected', reviewed_by = ?, review_note = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (reviewer["email"], body.note.strip(), now, change_id),
            )
        db.log_audit(
            "proposal_rejected",
            reviewer["email"],
            "policy_change",
            change_id,
            body.note.strip() or row["title"],
        )
        return {"id": change_id, "status": "rejected"}

    scheme_data = body.scheme_override
    if not scheme_data and row["extracted_json"]:
        scheme_data = json.loads(row["extracted_json"])
    if not scheme_data:
        raise HTTPException(
            status_code=400,
            detail="No structured scheme JSON attached to this proposal. Provide scheme_override JSON to publish.",
        )

    ok, errors = validate_scheme_payload(scheme_data)
    if not ok:
        raise HTTPException(
            status_code=422, detail={"message": "Invalid scheme schema", "errors": errors}
        )

    scheme_data.setdefault("last_checked", now[:10])
    saved = db.upsert_scheme(scheme_data, status="published", reviewed_by=reviewer["email"])
    vector_info = vector_store.upsert_scheme(saved)

    with db.get_conn() as conn:
        conn.execute(
            """
            UPDATE policy_changes
            SET status = 'approved', scheme_id = ?, extracted_json = ?, reviewed_by = ?, review_note = ?, reviewed_at = ?
            WHERE id = ?
            """,
            (
                saved["id"],
                json.dumps(saved, ensure_ascii=False),
                reviewer["email"],
                body.note.strip(),
                now,
                change_id,
            ),
        )
    db.log_audit(
        "scheme_published",
        reviewer["email"],
        "scheme",
        saved["id"],
        f"Approved from proposal {change_id}",
    )
    return {
        "id": change_id,
        "status": "approved",
        "scheme_id": saved["id"],
        "vector_index": vector_info,
    }


@router.post("/schemes", status_code=status.HTTP_201_CREATED)
def publish_scheme_direct(
    scheme: Dict[str, Any], reviewer: Dict[str, Any] = Depends(require_reviewer)
):
    ok, errors = validate_scheme_payload(scheme)
    if not ok:
        raise HTTPException(
            status_code=422, detail={"message": "Invalid scheme payload", "errors": errors}
        )
    scheme.setdefault("last_checked", db.utc_now()[:10])
    saved = db.upsert_scheme(scheme, status="published", reviewed_by=reviewer["email"])
    vector_store.upsert_scheme(saved)
    db.log_audit(
        "scheme_published_direct",
        reviewer["email"],
        "scheme",
        saved["id"],
        saved.get("name", {}).get("en", saved["id"]),
    )
    return saved


@router.delete("/schemes/{scheme_id}")
def delete_scheme(scheme_id: str, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    with db.get_conn() as conn:
        existing = conn.execute("SELECT id FROM schemes WHERE id = ?", (scheme_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Scheme not found in database registry.")
        conn.execute("DELETE FROM schemes WHERE id = ?", (scheme_id,))
    vector_store.delete_scheme(scheme_id)
    db.log_audit(
        "scheme_deleted", reviewer["email"], "scheme", scheme_id, "Removed from published registry"
    )
    return {"ok": True, "id": scheme_id}


@router.get("/rag/status")
def rag_status():
    """Return Pinecone vector store configuration and live index stats."""
    return vector_store.get_status()


@router.post("/rag/reindex")
def rag_reindex(reviewer: Dict[str, Any] = Depends(require_reviewer)):
    """Re-index all published verified schemes into Pinecone."""
    result = vector_store.reindex_all_schemes(get_all_published_schemes())
    db.log_audit(
        "rag_reindexed",
        reviewer["email"],
        "rag",
        result.get("index", "pinecone"),
        f"status={result['status']}, indexed={result['indexed']}/{result['total']}",
    )
    return result


@router.post("/circulars/ask")
def ask_circular(body: CircularAskBody, reviewer: Dict[str, Any] = Depends(require_reviewer)):
    """Answer questions about uploaded govt PDF circulars with exact page citations."""
    retrieval = "local"
    chunks = []
    if vector_store.is_pinecone_configured():
        chunks, vec_status = vector_store.search_circulars(
            body.question, doc_id=body.doc_id, top_k=5
        )
        if chunks:
            retrieval = vec_status

    if not chunks:
        # Local DB fallback over policy_changes.raw_text when Pinecone isn't configured
        with db.get_conn() as conn:
            if body.doc_id:
                rows = conn.execute(
                    "SELECT id, title, source_url, raw_text FROM policy_changes WHERE id = ?",
                    (body.doc_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, title, source_url, raw_text FROM policy_changes ORDER BY created_at DESC LIMIT 20"
                ).fetchall()
        tokens = {tok for tok in body.question.lower().split() if len(tok) >= 3}
        scored = []
        for r in rows:
            for c in vector_store.chunk_document_text(
                r["raw_text"] or "", r["id"], r["title"], r["source_url"] or ""
            ):
                txt = c["metadata"]["text"].lower()
                score = sum(1 for tok in tokens if tok in txt)
                if score > 0 or (body.doc_id and len(scored) < 3):
                    scored.append(
                        (
                            score,
                            {
                                "doc_id": c["metadata"]["doc_id"],
                                "title": c["metadata"]["title"],
                                "page": c["metadata"]["page"],
                                "source_url": c["metadata"]["source_url"],
                                "score": float(score),
                                "text": c["metadata"]["text"],
                            },
                        )
                    )
        scored.sort(key=lambda pair: pair[0], reverse=True)
        chunks = [pair[1] for pair in scored[:5]]

    if not chunks:
        return {
            "status": "abstained",
            "retrieval": retrieval,
            "provider": "local",
            "answer": (
                "इस प्रश्न से जुड़ा कोई अंश अपलोड किए गए परिपत्र / PDF में नहीं मिला।"
                if body.lang == "hi"
                else "No relevant excerpt was found in the uploaded circulars/PDFs for this question."
            ),
            "excerpts": [],
        }

    context = "\n\n---\n\n".join(
        f"[{c['title']} | Page {c['page']}]\n{c['text']}" for c in chunks
    )
    sys_prompt = (
        "You explain official government circulars accurately and cautiously. "
        "Answer ONLY from the EXCERPTS below, cite [Page N] for every claim, and never guarantee approval. "
        f"Reply in {'Hindi' if body.lang == 'hi' else 'English'}."
    )
    user_prompt = f"EXCERPTS:\n{context}\n\nQUESTION:\n{body.question}"
    llm_answer, provider = generate_llm_text(sys_prompt, user_prompt)
    if not llm_answer:
        top = chunks[0]
        llm_answer = (
            f"{top['title']} (पृष्ठ {top['page']}): {top['text'][:400]}"
            if body.lang == "hi"
            else f"{top['title']} (Page {top['page']}): {top['text'][:400]}"
        )
        provider = "local"

    return {
        "status": "grounded",
        "retrieval": retrieval,
        "provider": provider,
        "answer": llm_answer,
        "excerpts": chunks,
    }
