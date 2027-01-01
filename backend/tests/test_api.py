"""API tests: health, ticket lifecycle, AI suggestion review, KB, Zendesk.

AI generation runs unconfigured in tests, which exercises the honest
``FAILED`` suggestion path instead of calling a real Azure resource.
"""


def test_health_and_ready(client):
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    assert client.get("/api/v1/ready").json() == {"status": "ready"}


def test_ticket_lifecycle(client, ticket):
    ticket_id = ticket["id"]
    assert ticket["status"] == "NEW"

    listed = client.get("/api/v1/tickets").json()
    assert any(item["id"] == ticket_id for item in listed)

    detail = client.get(f"/api/v1/tickets/{ticket_id}").json()
    assert detail["messages"][0]["sender_type"] == "CUSTOMER"

    message = client.post(
        f"/api/v1/tickets/{ticket_id}/messages",
        json={"sender_type": "AGENT", "body_text": "We are looking into it."},
    )
    assert message.status_code == 200, message.text

    updated = client.patch(
        f"/api/v1/tickets/{ticket_id}", json={"status": "RESOLVED", "priority": "HIGH"}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "RESOLVED"
    assert updated.json()["priority"] == "HIGH"

    deleted = client.delete(f"/api/v1/tickets/{ticket_id}")
    assert deleted.json() == {"deleted": True, "ticket_id": ticket_id}
    assert client.get(f"/api/v1/tickets/{ticket_id}").status_code == 404


def test_missing_ticket_returns_404(client):
    assert client.get("/api/v1/tickets/does-not-exist").status_code == 404
    assert client.delete("/api/v1/tickets/does-not-exist").status_code == 404


def test_suggestion_review_flow_without_azure(client, ticket):
    created = client.post(
        "/api/v1/ai/suggestions", json={"ticket_id": ticket["id"], "include_kb": False}
    )
    assert created.status_code == 200, created.text
    suggestion_id = created.json()["suggestion_id"]
    # No Azure credentials in tests: generation must fail honestly, not fake it.
    assert created.json()["status"] == "FAILED"

    draft = client.patch(
        f"/api/v1/ai/suggestions/{suggestion_id}/draft",
        json={"reply_text": "Edited reply", "solution_text": "Edited solution"},
    )
    assert draft.status_code == 200, draft.text
    assert draft.json()["status"] == "IN_REVIEW"
    assert draft.json()["reply_text"] == "Edited reply"

    approved = client.post(f"/api/v1/ai/suggestions/{suggestion_id}/approve")
    assert approved.json()["status"] == "APPROVED"

    listed = client.get(f"/api/v1/tickets/{ticket['id']}/suggestions").json()
    assert [item["id"] for item in listed] == [suggestion_id]


def test_suggestion_for_missing_ticket_returns_404(client):
    response = client.post("/api/v1/ai/suggestions", json={"ticket_id": "nope"})
    assert response.status_code == 404


def test_kb_document_round_trip(client):
    upload = client.post(
        "/api/v1/kb/documents",
        data={"title": "Boot Guide", "tags": "laptop,boot"},
        files={"file": ("boot-guide.txt", b"Press F2 at startup to open BIOS.", "text/plain")},
    )
    assert upload.status_code == 200, upload.text
    doc_id = upload.json()["doc_id"]
    assert upload.json()["ingestion_status"] in {"INDEXED", "FAILED"}

    documents = client.get("/api/v1/kb/documents").json()
    assert any(doc["id"] == doc_id for doc in documents)

    content = client.get(f"/api/v1/kb/documents/{doc_id}/content").json()
    assert content["editable"] is True
    assert "BIOS" in content["content"]

    edited = client.put(
        f"/api/v1/kb/documents/{doc_id}/content",
        json={"content": "Updated: press F12 for the boot menu."},
    )
    assert edited.status_code == 200, edited.text

    deleted = client.delete(f"/api/v1/kb/documents/{doc_id}")
    assert deleted.json()["deleted"] is True
    assert client.get(f"/api/v1/kb/documents/{doc_id}").status_code == 404


def test_zendesk_ingest_creates_ticket(client):
    response = client.post(
        "/api/v1/tickets/ingest/zendesk",
        json={
            "subject": "Password reset",
            "description": "I cannot sign in.",
            "priority": "high",
            "requester": {"name": "Customer", "email": "customer@example.com"},
            "tags": ["account"],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["subject"] == "Password reset"
    assert response.json()["priority"] == "HIGH"


def test_placeholder_auth_and_admin_routes(client):
    assert client.post("/api/v1/auth/login", json={"username": "u", "password": "p"}).status_code == 501
    assert client.get("/api/v1/users/me").status_code == 501
    assert client.get("/api/v1/admin/users").status_code == 501
    assert client.get("/api/v1/admin/audit").status_code == 200
    config = client.get("/api/v1/admin/runtime-config")
    assert config.status_code == 200
    # Runtime config must never expose secrets.
    assert not any("key" in key or "secret" in key or "token" in key for key in config.json())
