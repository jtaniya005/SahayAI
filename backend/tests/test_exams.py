"""Unit and API tests for the Rajasthan Exams directory and chat integration."""

from __future__ import annotations


def test_list_exams_and_filters(client):
    res = client.get("/api/exams")
    assert res.status_code == 200
    all_exams = res.json()
    assert len(all_exams) >= 15

    rpsc = client.get("/api/exams?board=RPSC").json()
    assert len(rpsc) >= 4
    assert all(e["board_code"] == "RPSC" for e in rpsc)

    patwar = client.get("/api/exams?q=patwari").json()
    assert any(e["id"] == "rssb-patwari" for e in patwar)


def test_admin_exam_upsert_and_delete(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Exam Admin",
            "email": "exam-admin@example.com",
            "password": "password123",
            "group": "student",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    payload = {
        "id": "custom-raj-exam",
        "board_code": "RPSC",
        "category": "civil_services",
        "name": {"en": "Custom Exam", "hi": "कस्टम परीक्षा"},
        "board": {"en": "RPSC", "hi": "RPSC"},
        "official_url": "https://rpsc.rajasthan.gov.in/",
    }
    created = client.post("/api/admin/exams", json=payload, headers=headers)
    assert created.status_code == 201

    fetched = client.get("/api/exams/custom-raj-exam")
    assert fetched.status_code == 200
    assert fetched.json()["name"]["en"] == "Custom Exam"

    deleted = client.delete("/api/admin/exams/custom-raj-exam", headers=headers)
    assert deleted.status_code == 200


def test_chat_answers_rajasthan_exam_questions(client):
    res = client.post("/api/chat", json={"question": "Tell me about RPSC RAS exam", "lang": "en"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "grounded"
    assert body["retrieval"] == "exams"
    assert "RAS" in body["answer"]
    assert body["citations"][0]["url"] == "https://rpsc.rajasthan.gov.in/"
