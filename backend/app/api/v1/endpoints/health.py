"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.core import config
from app.services.exams import get_all_published_exams
from app.services.schemes import get_all_published_schemes
from app.services.storage import is_storage_configured
from app.services.vector_store import is_pinecone_configured

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    integrations = config.get_integrations_status()
    return {
        "status": "ok",
        "version": config.APP_VERSION,
        "app_env": config.APP_ENV,
        "schemes_count": len(get_all_published_schemes()),
        "exams_count": len(get_all_published_exams()),
        "active_llm_provider": integrations["active_llm_provider"],
        "database_mode": integrations["database_mode"],
        "supabase_storage_configured": is_storage_configured(),
        "pinecone_configured": is_pinecone_configured(),
        "configured_integrations": integrations["configured_count"],
        "total_integrations": integrations["total_count"],
        "allow_dev_reviewer": config.ALLOW_DEV_REVIEWER,
    }
