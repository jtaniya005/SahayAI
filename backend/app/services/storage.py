"""Supabase Storage adapter for official scheme documents (PDFs / circulars).

Uses the Supabase Storage REST API with SUPABASE_SECRET_KEY /
SUPABASE_SERVICE_ROLE_KEY on the backend only. Gracefully skips uploads when
not configured so local PDF ingestion continues to work seamlessly.
"""

from __future__ import annotations

import re
from typing import Any, Dict

import httpx

from app.core import config

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def is_storage_configured() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_SERVICE_ROLE_KEY)


def sanitize_filename(filename: str) -> str:
    base = (filename or "document.pdf").replace("\\", "/").split("/")[-1]
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or "document.pdf"


def upload_document(
    proposal_id: str,
    filename: str,
    content: bytes,
    content_type: str = "application/pdf",
) -> Dict[str, Any]:
    """Upload an official document to the configured Supabase Storage bucket."""
    if not is_storage_configured():
        return {
            "uploaded": False,
            "status": "skipped_missing_key",
            "message": "Set SUPABASE_URL and SUPABASE_SECRET_KEY (or SUPABASE_SERVICE_ROLE_KEY) in backend/.env to store PDFs in Supabase Storage.",
            "path": None,
            "bucket": config.SUPABASE_STORAGE_BUCKET,
        }

    safe_name = sanitize_filename(filename)
    bucket = config.SUPABASE_STORAGE_BUCKET
    object_path = f"proposals/{proposal_id}/{safe_name}"
    base_url = config.SUPABASE_URL.rstrip("/")
    upload_url = f"{base_url}/storage/v1/object/{bucket}/{object_path}"
    api_key = config.SUPABASE_SERVICE_ROLE_KEY
    headers = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Content-Type": content_type or "application/octet-stream",
        "x-upsert": "true",
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            res = client.post(upload_url, headers=headers, content=content)
            if res.status_code in {200, 201}:
                return {
                    "uploaded": True,
                    "status": "uploaded",
                    "bucket": bucket,
                    "path": object_path,
                    "message": "",
                }
            return {
                "uploaded": False,
                "status": f"storage_http_{res.status_code}",
                "bucket": bucket,
                "path": None,
                "message": res.text[:300],
            }
    except Exception as exc:
        return {
            "uploaded": False,
            "status": "storage_error",
            "bucket": bucket,
            "path": None,
            "message": str(exc),
        }
