"""Unit tests for Supabase Postgres & Storage adapter helpers."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from app.core import config
from app.db.database import parse_json_value, translate_placeholders
from app.services import storage


def test_translate_placeholders_basic_and_literals():
    sql = "SELECT * FROM users WHERE email = ? AND note != 'why?' AND pct LIKE '%50%' LIMIT ?"
    assert (
        translate_placeholders(sql)
        == "SELECT * FROM users WHERE email = %s AND note != 'why?' AND pct LIKE '%%50%%' LIMIT %s"
    )


def test_translate_placeholders_escaped_quotes():
    sql = "INSERT INTO t (a, b) VALUES ('it''s ?', ?)"
    assert translate_placeholders(sql) == "INSERT INTO t (a, b) VALUES ('it''s ?', %s)"


def test_parse_json_value_handles_str_and_dict():
    assert parse_json_value('{"id": "s1"}') == {"id": "s1"}
    assert parse_json_value({"id": "s1"}) == {"id": "s1"}
    assert parse_json_value("", default=[]) == []
    assert parse_json_value(None, default={}) == {}


def test_storage_sanitize_filename():
    assert storage.sanitize_filename("../../evil dir/my order (1).pdf") == "my_order_1_.pdf"
    assert storage.sanitize_filename("") == "document.pdf"


def test_storage_skips_when_secret_key_missing(monkeypatch):
    monkeypatch.setattr(config, "SUPABASE_SERVICE_ROLE_KEY", "")
    res = storage.upload_document("chg_123", "test.pdf", b"%PDF-1.4")
    assert res["uploaded"] is False
    assert res["status"] == "skipped_missing_key"


def test_storage_uploads_when_configured(monkeypatch):
    monkeypatch.setattr(config, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(config, "SUPABASE_SERVICE_ROLE_KEY", "sb_secret_test")
    monkeypatch.setattr(config, "SUPABASE_STORAGE_BUCKET", "scheme-documents")

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp

    with patch("app.services.storage.httpx.Client", return_value=mock_client):
        res = storage.upload_document("chg_abc", "guideline.pdf", b"%PDF-1.4", "application/pdf")

    assert res["uploaded"] is True
    assert res["status"] == "uploaded"
    assert res["path"] == "proposals/chg_abc/guideline.pdf"
    assert res["bucket"] == "scheme-documents"
