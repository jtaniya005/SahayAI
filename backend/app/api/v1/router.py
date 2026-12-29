"""Root API v1 router aggregating all feature routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import admin, auth, chat, exams, health, schemes, user_data

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(schemes.router)
api_router.include_router(exams.router)
api_router.include_router(user_data.router)
api_router.include_router(chat.router)
api_router.include_router(admin.router)
