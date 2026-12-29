"""End-to-end API integration tests for SahayAI."""

from __future__ import annotations


def test_api_end_to_end(client, sample_scheme):
    # 1. Health check
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    # 2. Integrations endpoint reports configured flags WITHOUT leaking secrets
    integ = client.get("/api/admin/integrations")
    assert integ.status_code == 200
    assert "test-secret-should-never-leak" not in integ.text
    gemini = next(i for i in integ.json()["items"] if i["id"] == "gemini")
    assert gemini["configured"] is True

    # 3. Chat guardrails
    g = client.post("/api/chat", json={"question": "Can you guarantee 100% approval?", "lang": "en"})
    assert g.status_code == 200
    assert g.json()["status"] == "abstained"

    pii = client.post("/api/chat", json={"question": "My aadhaar is 1234 5678 9012", "lang": "en"})
    assert pii.status_code == 200
    assert pii.json()["status"] == "abstained"

    # 4. Register -> Me
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Test",
            "email": "priya@example.com",
            "password": "password123",
            "group": "student",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "priya@example.com"

    # 5. Source registry + Proposal + Human Approval
    src = client.post(
        "/api/admin/sources",
        json={
            "domain": "https://sje.rajasthan.gov.in/home",
            "label": "SJE Rajasthan",
            "method": "manual",
        },
        headers=headers,
    )
    assert src.status_code == 201
    assert src.json()["domain"] == "sje.rajasthan.gov.in"

    prop = client.post(
        "/api/admin/policy-changes",
        json={
            "title": "Test Policy Draft",
            "summary": "Unit test proposal",
            "extracted_scheme": sample_scheme,
        },
        headers=headers,
    )
    assert prop.status_code == 201
    pid = prop.json()["id"]

    rev = client.post(
        f"/api/admin/policy-changes/{pid}/review",
        json={"decision": "approve", "note": "Verified in test"},
        headers=headers,
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "approved"

    # 6. Published scheme appears in eligibility check and history
    chk = client.post(
        "/api/eligibility/check",
        json={"group": "student", "domicile": "rajasthan", "income": 150000},
        headers=headers,
    )
    assert chk.status_code == 200
    assert len(chk.json()) == 1
    assert chk.json()[0]["result"] == "likely"

    hist = client.get("/api/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    # 7. Bookmarks & checklist persistence
    bm = client.post("/api/bookmarks/unit-test-income", headers=headers)
    assert bm.status_code == 200 and bm.json()["bookmarked"] is True

    cl = client.put(
        "/api/checklist",
        json={
            "doc_key": "unit-test-income:Income cert",
            "label": "Income cert",
            "scheme_id": "unit-test-income",
            "checked": True,
        },
        headers=headers,
    )
    assert cl.status_code == 200
    assert len(client.get("/api/checklist", headers=headers).json()) == 1

    # 8. Cleanup test scheme
    d = client.delete("/api/admin/schemes/unit-test-income", headers=headers)
    assert d.status_code == 200
