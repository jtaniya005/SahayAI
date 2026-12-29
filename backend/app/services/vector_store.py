"""Pinecone RAG adapter supporting both Document Schema (2026-07) and Vector indexes.

IMPORTANT:
- Pinecone is used ONLY for semantic retrieval (published schemes & uploaded PDF circulars).
- Eligibility decisions remain 100% deterministic in app.services.eligibility.
- Search results for citizen chat are always intersected with live published schemes
  so deleted/unapproved items can never leak into user answers.
- Defaults to Pinecone's built-in `multilingual-e5-large` model (Hindi, Hinglish & English).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core import config

_MAX_METADATA_TEXT = 900
_CIRCULARS_NAMESPACE = "circulars"
_PAGE_MARKER_RE = re.compile(r"\[Page\s+(\d+)\]")
_EMBED_BATCH_SIZE = 40
_DOCS_API_VERSION = "2026-07"

# Cache resolved index metadata: {key: {"host": str, "has_schema": bool}}
_INDEX_META_CACHE: Dict[str, Dict[str, Any]] = {}


def is_pinecone_configured() -> bool:
    return bool(config.PINECONE_API_KEY and config.PINECONE_INDEX)


def _get_client() -> Any:
    from pinecone import Pinecone

    return Pinecone(api_key=config.PINECONE_API_KEY)


def _open_index(pc: Any) -> Any:
    """Open Pinecone vector index whether PINECONE_INDEX is a name or a host URL."""
    target = config.PINECONE_INDEX.strip()
    if target.lower().startswith(("http://", "https://")):
        return pc.Index(host=target)
    return pc.Index(target)


def _docs_headers() -> Dict[str, str]:
    return {
        "Api-Key": config.PINECONE_API_KEY,
        "X-Pinecone-API-Version": _DOCS_API_VERSION,
        "Content-Type": "application/json",
    }


def _resolve_index_meta() -> Dict[str, Any]:
    """Detect whether the configured index uses Pinecone's Document Schema API (2026-07)."""
    target = config.PINECONE_INDEX.strip()
    if target in _INDEX_META_CACHE:
        return _INDEX_META_CACHE[target]

    if target.lower().startswith(("http://", "https://")):
        meta = {"host": target.rstrip("/"), "has_schema": False}
        _INDEX_META_CACHE[target] = meta
        return meta

    with httpx.Client(timeout=15.0) as client:
        res = client.get(
            f"https://api.pinecone.io/indexes/{target}",
            headers=_docs_headers(),
        )
        res.raise_for_status()
        data = res.json()

    host = str(data.get("host") or "").rstrip("/")
    if host and not host.startswith(("http://", "https://")):
        host = f"https://{host}"
    schema = data.get("schema")
    meta = {"host": host, "has_schema": bool(schema and schema.get("fields"))}
    _INDEX_META_CACHE[target] = meta
    return meta


def build_scheme_chunks(scheme: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Split a verified official scheme into citation-rich chunks for indexing."""
    sid = str(scheme["id"])
    name_en = (scheme.get("name") or {}).get("en", "")
    name_hi = (scheme.get("name") or {}).get("hi", "")
    title = (name_en or name_hi or sid)[:200]
    dept_en = (scheme.get("department") or {}).get("en", "")
    dept_hi = (scheme.get("department") or {}).get("hi", "")
    summary_en = (scheme.get("summary") or {}).get("en", "")
    summary_hi = (scheme.get("summary") or {}).get("hi", "")
    category = str(scheme.get("category") or "")
    groups = ",".join(scheme.get("groups") or ["citizen"])

    chunks: List[Dict[str, Any]] = []

    overview_text = (
        f"Scheme: {name_en} / {name_hi}. "
        f"Department: {dept_en} / {dept_hi}. "
        f"Category: {category}. Groups: {groups}. "
        f"Summary: {summary_en} {summary_hi}"
    ).strip()
    chunks.append(
        {
            "id": f"{sid}:overview",
            "title": title,
            "text": overview_text,
            "metadata": {
                "scheme_id": sid,
                "chunk_type": "overview",
                "category": category,
                "groups": groups,
                "text": overview_text[:_MAX_METADATA_TEXT],
            },
        }
    )

    for idx, rule in enumerate(scheme.get("rules") or [], start=1):
        label_en = (rule.get("label") or {}).get("en", "")
        label_hi = (rule.get("label") or {}).get("hi", "")
        help_en = (rule.get("help") or {}).get("en", "")
        help_hi = (rule.get("help") or {}).get("hi", "")
        src = rule.get("source") or {}
        rule_text = (
            f"Scheme: {name_en} / {name_hi}. "
            f"Rule ({rule.get('field')} {rule.get('op')} {rule.get('value')}): "
            f"{label_en} {label_hi} {help_en} {help_hi}. "
            f"Source: {src.get('title', '')} Sec {src.get('section', '')} Page {src.get('page', '')} "
            f"Clause {src.get('clause', '')}."
        ).strip()
        chunks.append(
            {
                "id": f"{sid}:rule:{idx}",
                "title": title,
                "text": rule_text,
                "metadata": {
                    "scheme_id": sid,
                    "chunk_type": "rule",
                    "field": str(rule.get("field") or ""),
                    "source_title": str(src.get("title") or ""),
                    "section": str(src.get("section") or ""),
                    "page": str(src.get("page") or ""),
                    "text": rule_text[:_MAX_METADATA_TEXT],
                },
            }
        )

    docs = scheme.get("documents") or []
    if docs:
        doc_lines = [
            f"{d.get('en', '')} {d.get('hi', '')}".strip() for d in docs if isinstance(d, dict)
        ]
        if doc_lines:
            doc_text = f"Scheme: {name_en} / {name_hi}. Required documents: " + "; ".join(doc_lines)
            chunks.append(
                {
                    "id": f"{sid}:documents",
                    "title": title,
                    "text": doc_text,
                    "metadata": {
                        "scheme_id": sid,
                        "chunk_type": "documents",
                        "text": doc_text[:_MAX_METADATA_TEXT],
                    },
                }
            )

    return chunks


def _embed_with_gemini(texts: List[str]) -> List[List[float]]:
    vectors: List[List[float]] = []
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"text-embedding-004:embedContent?key={config.GEMINI_API_KEY}"
    )
    with httpx.Client(timeout=25.0) as client:
        for t in texts:
            res = client.post(url, json={"content": {"parts": [{"text": t}]}})
            res.raise_for_status()
            vectors.append(res.json()["embedding"]["values"])
    return vectors


def _embed_with_openai(texts: List[str]) -> List[List[float]]:
    with httpx.Client(timeout=25.0) as client:
        res = client.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={"model": "text-embedding-3-small", "input": texts},
        )
        res.raise_for_status()
        data = sorted(res.json()["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in data]


def _embed_with_pinecone(pc: Any, texts: List[str], input_type: str) -> List[List[float]]:
    result = pc.inference.embed(
        model=config.PINECONE_EMBED_MODEL,
        inputs=texts,
        parameters={"input_type": input_type, "truncate": "END"},
    )
    vectors: List[List[float]] = []
    for item in result:
        vals = item["values"] if isinstance(item, dict) else item.values
        vectors.append(list(vals))
    return vectors


def embed_texts(
    texts: List[str], input_type: str = "passage", pc: Any = None
) -> Tuple[Optional[List[List[float]]], str]:
    """Generate embeddings via configured provider (defaults to Pinecone Inference)."""
    if not texts:
        return [], "empty"

    pref = config.EMBEDDING_PROVIDER or "auto"
    try:
        if pref == "gemini" and config.GEMINI_API_KEY:
            return _embed_with_gemini(texts), "gemini"
        if pref == "openai" and config.OPENAI_API_KEY:
            return _embed_with_openai(texts), "openai"
        if pref in {"auto", "pinecone"} and is_pinecone_configured():
            client = pc or _get_client()
            return _embed_with_pinecone(client, texts, input_type), f"pinecone:{config.PINECONE_EMBED_MODEL}"
        if pref == "auto" and config.GEMINI_API_KEY:
            return _embed_with_gemini(texts), "gemini"
        if pref == "auto" and config.OPENAI_API_KEY:
            return _embed_with_openai(texts), "openai"
    except Exception as exc:
        return None, f"embed_error:{type(exc).__name__}"
    return None, "needs_embedding_key"


def _docs_upsert(host: str, namespace: str, documents: List[Dict[str, Any]]) -> None:
    with httpx.Client(timeout=30.0) as client:
        for i in range(0, len(documents), 50):
            res = client.post(
                f"{host}/namespaces/{namespace}/documents/upsert",
                headers=_docs_headers(),
                json={"documents": documents[i : i + 50]},
            )
            res.raise_for_status()


def _docs_delete_by_filter(host: str, namespace: str, eq_filter: Dict[str, Any]) -> None:
    with httpx.Client(timeout=20.0) as client:
        res = client.post(
            f"{host}/namespaces/{namespace}/documents/delete",
            headers=_docs_headers(),
            json={"filter": eq_filter},
        )
        res.raise_for_status()


def _docs_search(
    host: str,
    namespace: str,
    query: str,
    top_k: int,
    include_fields: List[str],
    eq_filter: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    body: Dict[str, Any] = {
        "score_by": [{"field": "chunk_text", "type": "embed", "query": query}],
        "top_k": top_k,
        "include_fields": include_fields,
    }
    if eq_filter:
        body["filter"] = eq_filter
    with httpx.Client(timeout=25.0) as client:
        res = client.post(
            f"{host}/namespaces/{namespace}/documents/search",
            headers=_docs_headers(),
            json=body,
        )
        res.raise_for_status()
        return res.json().get("matches", [])


def upsert_scheme(scheme: Dict[str, Any]) -> Dict[str, Any]:
    """Index (or re-index) a single verified scheme in Pinecone."""
    if not is_pinecone_configured():
        return {"indexed": False, "status": "skipped_not_configured", "chunks": 0}

    chunks = build_scheme_chunks(scheme)
    if not chunks:
        return {"indexed": False, "status": "no_chunks", "chunks": 0}

    try:
        meta = _resolve_index_meta()
        if meta["has_schema"]:
            try:
                _docs_delete_by_filter(
                    meta["host"], config.PINECONE_NAMESPACE, {"scheme_id": str(scheme["id"])}
                )
            except Exception:
                pass
            docs = [
                {
                    "_id": c["id"],
                    "title": c["title"],
                    "chunk_text": c["text"],
                    "scheme_id": c["metadata"]["scheme_id"],
                    "chunk_type": c["metadata"]["chunk_type"],
                    "category": str(c["metadata"].get("category", "")),
                    "groups": str(c["metadata"].get("groups", "")),
                    "section": str(c["metadata"].get("section", "")),
                    "page": str(c["metadata"].get("page", "")),
                }
                for c in chunks
            ]
            _docs_upsert(meta["host"], config.PINECONE_NAMESPACE, docs)
            return {
                "indexed": True,
                "status": "indexed",
                "mode": "documents_api",
                "chunks": len(docs),
                "namespace": config.PINECONE_NAMESPACE,
            }

        pc = _get_client()
        vectors, embed_provider = embed_texts(
            [c["text"] for c in chunks], input_type="passage", pc=pc
        )
        if not vectors:
            return {"indexed": False, "status": embed_provider, "chunks": 0}

        index = _open_index(pc)
        try:
            index.delete(
                filter={"scheme_id": {"$eq": str(scheme["id"])}},
                namespace=config.PINECONE_NAMESPACE,
            )
        except Exception:
            pass

        payload = [
            {"id": c["id"], "values": vec, "metadata": c["metadata"]}
            for c, vec in zip(chunks, vectors)
        ]
        index.upsert(vectors=payload, namespace=config.PINECONE_NAMESPACE)
        return {
            "indexed": True,
            "status": "indexed",
            "mode": "vectors_api",
            "chunks": len(payload),
            "embed_provider": embed_provider,
            "namespace": config.PINECONE_NAMESPACE,
        }
    except Exception as exc:
        return {
            "indexed": False,
            "status": f"pinecone_error:{type(exc).__name__}",
            "chunks": 0,
            "message": str(exc),
        }


def delete_scheme(scheme_id: str) -> Dict[str, Any]:
    """Delete all vectors/documents belonging to a scheme from Pinecone."""
    if not is_pinecone_configured():
        return {"deleted": False, "status": "skipped_not_configured"}
    try:
        meta = _resolve_index_meta()
        if meta["has_schema"]:
            _docs_delete_by_filter(
                meta["host"], config.PINECONE_NAMESPACE, {"scheme_id": str(scheme_id)}
            )
            return {"deleted": True, "status": "deleted", "scheme_id": scheme_id}

        pc = _get_client()
        index = _open_index(pc)
        index.delete(
            filter={"scheme_id": {"$eq": str(scheme_id)}},
            namespace=config.PINECONE_NAMESPACE,
        )
        return {"deleted": True, "status": "deleted", "scheme_id": scheme_id}
    except Exception as exc:
        return {
            "deleted": False,
            "status": f"pinecone_error:{type(exc).__name__}",
            "message": str(exc),
        }


def search_schemes(
    query: str, schemes: List[Dict[str, Any]], top_k: int = 5
) -> Tuple[List[Dict[str, Any]], str]:
    """Semantic search over indexed verified schemes.

    Always intersects Pinecone matches with the live published `schemes` list.
    """
    if not is_pinecone_configured() or not schemes or not query.strip():
        return [], "skipped"

    by_id = {str(s["id"]): s for s in schemes}
    try:
        meta = _resolve_index_meta()
        if meta["has_schema"]:
            matches = _docs_search(
                meta["host"],
                config.PINECONE_NAMESPACE,
                query,
                top_k=max(top_k * 2, 10),
                include_fields=["scheme_id", "title", "chunk_text"],
            )
            ordered: List[Dict[str, Any]] = []
            seen: set[str] = set()
            for m in matches:
                sid = str(m.get("scheme_id") or "")
                if sid and sid in by_id and sid not in seen:
                    seen.add(sid)
                    ordered.append(by_id[sid])
                    if len(ordered) >= top_k:
                        break
            return ordered, "pinecone" if ordered else "pinecone_no_match"

        pc = _get_client()
        vectors, embed_status = embed_texts([query], input_type="query", pc=pc)
        if not vectors:
            return [], embed_status

        index = _open_index(pc)
        res = index.query(
            vector=vectors[0],
            top_k=max(top_k * 2, 10),
            include_metadata=True,
            namespace=config.PINECONE_NAMESPACE,
        )
        matches = res.get("matches", []) if isinstance(res, dict) else getattr(res, "matches", [])
        ordered = []
        seen = set()
        for m in matches:
            md = m.get("metadata", {}) if isinstance(m, dict) else getattr(m, "metadata", {}) or {}
            sid = str(md.get("scheme_id") or "")
            if sid and sid in by_id and sid not in seen:
                seen.add(sid)
                ordered.append(by_id[sid])
                if len(ordered) >= top_k:
                    break
        return ordered, "pinecone" if ordered else "pinecone_no_match"
    except Exception as exc:
        return [], f"pinecone_error:{type(exc).__name__}"


def chunk_document_text(
    raw_text: str,
    doc_id: str,
    title: str,
    source_url: str = "",
    chunk_size: int = 800,
    overlap: int = 120,
) -> List[Dict[str, Any]]:
    """Split extracted circular/PDF text into page-aware overlapping chunks."""
    text = (raw_text or "").strip()
    if not text:
        return []

    parts = _PAGE_MARKER_RE.split(text)
    pages: List[Tuple[int, str]] = []
    if len(parts) > 1:
        if parts[0].strip():
            pages.append((1, parts[0].strip()))
        for i in range(1, len(parts) - 1, 2):
            page_no = int(parts[i])
            body = parts[i + 1].strip()
            if body:
                pages.append((page_no, body))
    else:
        pages.append((1, text))

    chunks: List[Dict[str, Any]] = []
    step = max(chunk_size - overlap, 100)
    counter = 0
    for page_no, body in pages:
        start = 0
        while start < len(body):
            segment = body[start : start + chunk_size].strip()
            if segment:
                counter += 1
                chunks.append(
                    {
                        "id": f"{doc_id}:p{page_no}:c{counter}",
                        "text": f"{title} [Page {page_no}]\n{segment}",
                        "metadata": {
                            "doc_id": str(doc_id),
                            "chunk_type": "circular",
                            "title": title[:200],
                            "page": page_no,
                            "source_url": source_url[:300],
                            "text": segment[:_MAX_METADATA_TEXT],
                        },
                    }
                )
            if start + chunk_size >= len(body):
                break
            start += step
    return chunks


def index_circular(
    doc_id: str,
    title: str,
    raw_text: str,
    source_url: str = "",
) -> Dict[str, Any]:
    """Chunk and index an uploaded PDF circular into Pinecone's circulars namespace."""
    if not is_pinecone_configured():
        return {
            "indexed": False,
            "status": "skipped_not_configured",
            "chunks": 0,
            "namespace": _CIRCULARS_NAMESPACE,
        }

    chunks = chunk_document_text(raw_text, doc_id=doc_id, title=title, source_url=source_url)
    if not chunks:
        return {"indexed": False, "status": "empty_text", "chunks": 0, "namespace": _CIRCULARS_NAMESPACE}

    try:
        meta = _resolve_index_meta()
        if meta["has_schema"]:
            try:
                _docs_delete_by_filter(meta["host"], _CIRCULARS_NAMESPACE, {"doc_id": str(doc_id)})
            except Exception:
                pass
            docs = [
                {
                    "_id": c["id"],
                    "title": c["metadata"]["title"],
                    "chunk_text": c["metadata"]["text"],
                    "doc_id": c["metadata"]["doc_id"],
                    "chunk_type": "circular",
                    "page": c["metadata"]["page"],
                    "source_url": c["metadata"]["source_url"],
                }
                for c in chunks
            ]
            _docs_upsert(meta["host"], _CIRCULARS_NAMESPACE, docs)
            return {
                "indexed": True,
                "status": "indexed",
                "mode": "documents_api",
                "chunks": len(docs),
                "namespace": _CIRCULARS_NAMESPACE,
            }

        pc = _get_client()
        index = _open_index(pc)
        all_vectors: List[List[float]] = []
        embed_provider = ""
        for i in range(0, len(chunks), _EMBED_BATCH_SIZE):
            batch_texts = [c["text"] for c in chunks[i : i + _EMBED_BATCH_SIZE]]
            vecs, embed_provider = embed_texts(batch_texts, input_type="passage", pc=pc)
            if not vecs:
                return {"indexed": False, "status": embed_provider, "chunks": 0}
            all_vectors.extend(vecs)

        try:
            index.delete(
                filter={"doc_id": {"$eq": str(doc_id)}},
                namespace=_CIRCULARS_NAMESPACE,
            )
        except Exception:
            pass

        payload = [
            {"id": c["id"], "values": vec, "metadata": c["metadata"]}
            for c, vec in zip(chunks, all_vectors)
        ]
        for i in range(0, len(payload), 100):
            index.upsert(vectors=payload[i : i + 100], namespace=_CIRCULARS_NAMESPACE)

        return {
            "indexed": True,
            "status": "indexed",
            "mode": "vectors_api",
            "chunks": len(payload),
            "embed_provider": embed_provider,
            "namespace": _CIRCULARS_NAMESPACE,
        }
    except Exception as exc:
        return {
            "indexed": False,
            "status": f"pinecone_error:{type(exc).__name__}",
            "chunks": 0,
            "message": str(exc),
        }


def search_circulars(
    query: str, doc_id: Optional[str] = None, top_k: int = 5
) -> Tuple[List[Dict[str, Any]], str]:
    """Semantic search over uploaded PDF circulars in Pinecone."""
    if not is_pinecone_configured() or not query.strip():
        return [], "skipped"
    try:
        meta = _resolve_index_meta()
        if meta["has_schema"]:
            eq_filter = {"doc_id": str(doc_id)} if doc_id else None
            matches = _docs_search(
                meta["host"],
                _CIRCULARS_NAMESPACE,
                query,
                top_k=top_k,
                include_fields=["doc_id", "title", "page", "source_url", "chunk_text"],
                eq_filter=eq_filter,
            )
            out = [
                {
                    "doc_id": m.get("doc_id", ""),
                    "title": m.get("title", ""),
                    "page": int(m.get("page") or 1),
                    "source_url": m.get("source_url", ""),
                    "score": round(float(m.get("_score") or 0.0), 4),
                    "text": m.get("chunk_text", ""),
                }
                for m in matches
            ]
            return out, "pinecone" if out else "pinecone_no_match"

        pc = _get_client()
        vectors, embed_status = embed_texts([query], input_type="query", pc=pc)
        if not vectors:
            return [], embed_status

        index = _open_index(pc)
        query_kwargs: Dict[str, Any] = {
            "vector": vectors[0],
            "top_k": top_k,
            "include_metadata": True,
            "namespace": _CIRCULARS_NAMESPACE,
        }
        if doc_id:
            query_kwargs["filter"] = {"doc_id": {"$eq": str(doc_id)}}

        res = index.query(**query_kwargs)
        matches = res.get("matches", []) if isinstance(res, dict) else getattr(res, "matches", [])
        out = []
        for m in matches:
            md = m.get("metadata", {}) if isinstance(m, dict) else getattr(m, "metadata", {}) or {}
            score = m.get("score", 0.0) if isinstance(m, dict) else getattr(m, "score", 0.0)
            out.append(
                {
                    "doc_id": md.get("doc_id", ""),
                    "title": md.get("title", ""),
                    "page": int(md.get("page") or 1),
                    "source_url": md.get("source_url", ""),
                    "score": round(float(score or 0.0), 4),
                    "text": md.get("text", ""),
                }
            )
        return out, "pinecone" if out else "pinecone_no_match"
    except Exception as exc:
        return [], f"pinecone_error:{type(exc).__name__}"


def reindex_all_schemes(schemes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Re-index all currently published schemes into Pinecone."""
    if not is_pinecone_configured():
        return {
            "status": "skipped_not_configured",
            "message": "Set PINECONE_API_KEY and PINECONE_INDEX in backend/.env first.",
            "total": len(schemes),
            "indexed": 0,
            "failed": 0,
        }
    indexed = 0
    failed = 0
    total_chunks = 0
    for s in schemes:
        res = upsert_scheme(s)
        if res.get("indexed"):
            indexed += 1
            total_chunks += int(res.get("chunks") or 0)
        else:
            failed += 1
    return {
        "status": "ok" if failed == 0 else "partial",
        "index": config.PINECONE_INDEX,
        "namespace": config.PINECONE_NAMESPACE,
        "total": len(schemes),
        "indexed": indexed,
        "failed": failed,
        "chunks": total_chunks,
    }


def get_status() -> Dict[str, Any]:
    """Return Pinecone configuration status and optional live index stats."""
    base: Dict[str, Any] = {
        "configured": is_pinecone_configured(),
        "index": config.PINECONE_INDEX or None,
        "namespace": config.PINECONE_NAMESPACE,
        "embed_model": config.PINECONE_EMBED_MODEL,
        "embedding_provider": config.EMBEDDING_PROVIDER,
    }
    if not is_pinecone_configured():
        return base
    try:
        meta = _resolve_index_meta()
        base["mode"] = "documents_api" if meta["has_schema"] else "vectors_api"
        pc = _get_client()
        stats = _open_index(pc).describe_index_stats()
        ns_stats = (
            stats.get("namespaces", {})
            if isinstance(stats, dict)
            else getattr(stats, "namespaces", {}) or {}
        )
        total = (
            stats.get("total_vector_count", 0)
            if isinstance(stats, dict)
            else getattr(stats, "total_vector_count", 0)
        )
        base["reachable"] = True
        base["total_vectors"] = int(total or 0)
        ns_entry = ns_stats.get(config.PINECONE_NAMESPACE, {})
        base["namespace_vectors"] = int(
            ns_entry.get("vector_count", 0)
            if isinstance(ns_entry, dict)
            else getattr(ns_entry, "vector_count", 0)
        )
        circ_entry = ns_stats.get(_CIRCULARS_NAMESPACE, {})
        base["circulars_vectors"] = int(
            circ_entry.get("vector_count", 0)
            if isinstance(circ_entry, dict)
            else getattr(circ_entry, "vector_count", 0)
        )
    except Exception as exc:
        base["reachable"] = False
        base["error"] = f"{type(exc).__name__}: {exc}"
    return base
