"""Unit tests for Pinecone vector store RAG service and chat fallback."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from app.core import config
from app.services import chat, vector_store


def test_build_scheme_chunks_includes_overview_rules_and_docs(sample_scheme):
    chunks = vector_store.build_scheme_chunks(sample_scheme)
    ids = [c["id"] for c in chunks]
    assert "unit-test-income:overview" in ids
    assert "unit-test-income:rule:1" in ids
    assert "unit-test-income:rule:2" in ids
    assert "unit-test-income:documents" in ids
    assert all(c["metadata"]["scheme_id"] == "unit-test-income" for c in chunks)


def test_pinecone_skips_gracefully_when_unconfigured(monkeypatch, sample_scheme):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "")
    monkeypatch.setattr(config, "PINECONE_INDEX", "")

    assert vector_store.is_pinecone_configured() is False
    assert vector_store.upsert_scheme(sample_scheme)["status"] == "skipped_not_configured"
    assert vector_store.delete_scheme("unit-test-income")["status"] == "skipped_not_configured"
    assert vector_store.search_schemes("income", [sample_scheme]) == ([], "skipped")


def test_pinecone_upsert_and_delete_with_mock(monkeypatch, sample_scheme):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "pcsk_test")
    monkeypatch.setattr(config, "PINECONE_INDEX", "sahayai-schemes")
    monkeypatch.setattr(config, "PINECONE_NAMESPACE", "schemes")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "pinecone")

    mock_index = MagicMock()
    mock_pc = MagicMock()
    mock_pc.Index.return_value = mock_index
    mock_pc.inference.embed.return_value = [
        {"values": [0.1, 0.2, 0.3]},
        {"values": [0.2, 0.3, 0.4]},
        {"values": [0.3, 0.4, 0.5]},
        {"values": [0.4, 0.5, 0.6]},
    ]

    with (
        patch(
            "app.services.vector_store._resolve_index_meta",
            return_value={"host": "https://mock.pinecone.io", "has_schema": False},
        ),
        patch("app.services.vector_store._get_client", return_value=mock_pc),
    ):
        up = vector_store.upsert_scheme(sample_scheme)
        dl = vector_store.delete_scheme("unit-test-income")

    assert up["indexed"] is True
    assert up["mode"] == "vectors_api"
    assert up["chunks"] == 4
    assert mock_index.upsert.called
    assert dl["deleted"] is True
    assert mock_index.delete.called


def test_pinecone_search_filters_out_unpublished_schemes(monkeypatch, sample_scheme):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "pcsk_test")
    monkeypatch.setattr(config, "PINECONE_INDEX", "sahayai-schemes")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "pinecone")

    mock_index = MagicMock()
    mock_index.query.return_value = {
        "matches": [
            {"id": "deleted-scheme:overview", "metadata": {"scheme_id": "deleted-scheme"}},
            {"id": "unit-test-income:overview", "metadata": {"scheme_id": "unit-test-income"}},
        ]
    }
    mock_pc = MagicMock()
    mock_pc.Index.return_value = mock_index
    mock_pc.inference.embed.return_value = [{"values": [0.1, 0.2, 0.3]}]

    with (
        patch(
            "app.services.vector_store._resolve_index_meta",
            return_value={"host": "https://mock.pinecone.io", "has_schema": False},
        ),
        patch("app.services.vector_store._get_client", return_value=mock_pc),
    ):
        matches, status = vector_store.search_schemes("scholarship income", [sample_scheme])

    assert status == "pinecone"
    assert [m["id"] for m in matches] == ["unit-test-income"]


def test_chat_uses_pinecone_retrieval_and_falls_back(monkeypatch, sample_scheme):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "pcsk_test")
    monkeypatch.setattr(config, "PINECONE_INDEX", "sahayai-schemes")

    with patch(
        "app.services.vector_store.search_schemes",
        return_value=([sample_scheme], "pinecone"),
    ):
        reply = chat.answer_grounded_chat("income limit kya hai", "en", [sample_scheme])

    assert reply["status"] == "grounded"
    assert reply["retrieval"] == "pinecone"


def test_chunk_document_text_preserves_page_numbers():
    raw = "[Page 1]\nAnnual family income must not exceed Rs 250000.\n\n[Page 2]\nSubmit Rajasthan domicile certificate."
    chunks = vector_store.chunk_document_text(
        raw, doc_id="chg_1", title="Scholarship Circular 2026", source_url="https://sje.rajasthan.gov.in"
    )
    assert len(chunks) == 2
    assert chunks[0]["metadata"]["page"] == 1
    assert chunks[1]["metadata"]["page"] == 2
    assert chunks[0]["metadata"]["doc_id"] == "chg_1"
    assert chunks[0]["metadata"]["chunk_type"] == "circular"


def test_index_and_search_circular_with_mock(monkeypatch):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "pcsk_test")
    monkeypatch.setattr(config, "PINECONE_INDEX", "sahayai-schemes")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "pinecone")

    mock_index = MagicMock()
    mock_index.query.return_value = {
        "matches": [
            {
                "score": 0.91,
                "metadata": {
                    "doc_id": "chg_99",
                    "title": "Test Circular",
                    "page": 2,
                    "source_url": "https://raj.gov.in/c.pdf",
                    "text": "Maximum family income limit is 250000.",
                },
            }
        ]
    }
    mock_pc = MagicMock()
    mock_pc.Index.return_value = mock_index
    mock_pc.inference.embed.return_value = [{"values": [0.1, 0.2, 0.3]}]

    with (
        patch(
            "app.services.vector_store._resolve_index_meta",
            return_value={"host": "https://mock.pinecone.io", "has_schema": False},
        ),
        patch("app.services.vector_store._get_client", return_value=mock_pc),
    ):
        idx = vector_store.index_circular("chg_99", "Test Circular", "[Page 2]\nMaximum family income limit is 250000.")
        hits, status = vector_store.search_circulars("income limit", doc_id="chg_99")

    assert idx["indexed"] is True
    assert idx["namespace"] == "circulars"
    assert status == "pinecone"
    assert hits[0]["page"] == 2
    assert hits[0]["doc_id"] == "chg_99"


def test_pinecone_documents_api_mode_with_mock(monkeypatch):
    monkeypatch.setattr(config, "PINECONE_API_KEY", "pcsk_test")
    monkeypatch.setattr(config, "PINECONE_INDEX", "sahayai")

    with (
        patch(
            "app.services.vector_store._resolve_index_meta",
            return_value={"host": "https://sahayai.pinecone.io", "has_schema": True},
        ),
        patch("app.services.vector_store._docs_delete_by_filter") as mock_del,
        patch("app.services.vector_store._docs_upsert") as mock_up,
        patch(
            "app.services.vector_store._docs_search",
            return_value=[
                {
                    "_id": "chg_d:p2:c1",
                    "_score": 0.83,
                    "doc_id": "chg_d",
                    "title": "Circular",
                    "page": 2.0,
                    "source_url": "https://raj.gov.in/a.pdf",
                    "chunk_text": "Income limit is 250000.",
                }
            ],
        ),
    ):
        idx = vector_store.index_circular("chg_d", "Circular", "[Page 2]\nIncome limit is 250000.")
        hits, status = vector_store.search_circulars("income limit kitni hai", doc_id="chg_d")

    assert idx["indexed"] is True
    assert idx["mode"] == "documents_api"
    assert mock_del.called and mock_up.called
    assert status == "pinecone"
    assert hits[0]["page"] == 2
    assert hits[0]["score"] == 0.83


def test_circular_ask_endpoint_local_fallback(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Circular Reviewer",
            "email": "reviewer-circ@example.com",
            "password": "password123",
            "group": "student",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    upload = client.post(
        "/api/admin/ingest-pdf",
        headers=headers,
        data={"title": "Demo Circular", "source_url": "https://sje.rajasthan.gov.in/demo.txt"},
        files={"file": ("demo.txt", b"[Page 1]\nScholarship income ceiling is 250000 rupees.", "text/plain")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["id"]
    assert "vector_index" in upload.json()
    assert "storage" in upload.json()

    ask = client.post(
        "/api/admin/circulars/ask",
        headers=headers,
        json={"question": "What is the scholarship income ceiling?", "doc_id": doc_id, "lang": "en"},
    )
    assert ask.status_code == 200
    body = ask.json()
    assert body["status"] == "grounded"
    assert body["excerpts"][0]["page"] == 1
    assert "250000" in body["answer"]
