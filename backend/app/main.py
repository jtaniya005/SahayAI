"""SahayAI FastAPI application entrypoint and app factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core import config
from app.core.middleware import security_and_rate_limit
from app.core.security import bootstrap_admin_if_configured
from app.db.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    bootstrap_admin_if_configured()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title=config.APP_TITLE,
        version=config.APP_VERSION,
        description=config.APP_DESCRIPTION,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS if config.CORS_ORIGINS else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.middleware("http")(security_and_rate_limit)
    application.include_router(api_router, prefix="/api")
    return application


app = create_app()
