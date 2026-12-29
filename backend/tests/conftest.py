"""Pytest configuration with an isolated temporary SQLite database."""

from __future__ import annotations

import os
import tempfile

# Configure isolated test environment before importing app modules
# (prevents pytest from touching live Supabase Postgres or Storage from backend/.env)
_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_PATH"] = _TMP_DB.name
os.environ["DATABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
os.environ["SUPABASE_SECRET_KEY"] = ""
os.environ["PINECONE_API_KEY"] = ""
os.environ["PINECONE_INDEX"] = ""
os.environ["APP_ENV"] = "development"
os.environ["ALLOW_DEV_REVIEWER"] = "true"
os.environ["GEMINI_API_KEY"] = "test-secret-should-never-leak"

import pytest
from fastapi.testclient import TestClient

from app.db import database as db
from app.main import app

TEST_INCOME_SCHEME = {
    "id": "unit-test-income",
    "groups": ["student"],
    "category": "income",
    "name": {"hi": "Test Income", "en": "Test Income"},
    "rules": [
        {
            "field": "domicile",
            "op": "eq",
            "value": "rajasthan",
            "label": {"hi": "Domicile", "en": "Domicile"},
            "source": {"title": "Test", "page": 1, "clause": "Test", "url": None},
        },
        {
            "field": "income",
            "op": "lte",
            "value": 250000,
            "label": {"hi": "Income", "en": "Income"},
            "source": {"title": "Test", "page": 1, "clause": "Test", "url": None},
        },
    ],
    "documents": [{"hi": "Income cert", "en": "Income cert"}],
}


@pytest.fixture(scope="session")
def sample_scheme():
    return TEST_INCOME_SCHEME


@pytest.fixture(scope="module")
def client():
    db.init_db()
    with TestClient(app) as c:
        yield c


def pytest_sessionfinish(session, exitstatus):
    try:
        os.unlink(_TMP_DB.name)
    except OSError:
        pass
