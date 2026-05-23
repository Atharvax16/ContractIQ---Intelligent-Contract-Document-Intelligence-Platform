"""Tests for the document API: upload, list, filter, detail, status, stats."""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _mock_external(monkeypatch):
    """Stub out object storage and the Celery dispatch for every test here."""
    from app.api.routes import documents as documents_route
    from app.services import storage

    monkeypatch.setattr(storage, "ensure_bucket", lambda: None)
    monkeypatch.setattr(
        storage, "upload_bytes", lambda key, data, content_type: key
    )
    monkeypatch.setattr(documents_route, "dispatch_processing", lambda doc_id: None)


async def _upload(client, name="contract.pdf", content_type="application/pdf"):
    return await client.post(
        "/api/documents/upload",
        files={"file": (name, b"%PDF-1.4 fake contract bytes", content_type)},
    )


async def test_upload_requires_authentication(client):
    response = await _upload(client)
    assert response.status_code == 401


async def test_upload_pdf_success(auth_client):
    response = await _upload(auth_client)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "uploaded"
    assert body["original_filename"] == "contract.pdf"
    assert body["id"] > 0


async def test_upload_docx_success(auth_client):
    response = await _upload(
        auth_client,
        name="agreement.docx",
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
    )
    assert response.status_code == 201
    assert response.json()["status"] == "uploaded"


async def test_upload_rejects_unsupported_type(auth_client):
    response = await auth_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert response.status_code == 415


async def test_upload_rejects_empty_file(auth_client):
    response = await auth_client.post(
        "/api/documents/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400


async def test_list_documents_empty(auth_client):
    response = await auth_client.get("/api/documents")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []
    assert body["page"] == 1


async def test_list_documents_after_upload(auth_client):
    await _upload(auth_client)
    await _upload(auth_client)
    response = await auth_client.get("/api/documents")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


async def test_list_documents_filter_by_status(auth_client):
    await _upload(auth_client)
    matching = await auth_client.get("/api/documents", params={"status": "uploaded"})
    assert matching.json()["total"] == 1
    non_matching = await auth_client.get(
        "/api/documents", params={"status": "processed"}
    )
    assert non_matching.json()["total"] == 0


async def test_list_documents_pagination(auth_client):
    for _ in range(3):
        await _upload(auth_client)
    page_one = await auth_client.get(
        "/api/documents", params={"page": 1, "page_size": 2}
    )
    body = page_one.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["pages"] == 2


async def test_get_document_detail(auth_client):
    upload = await _upload(auth_client)
    document_id = upload.json()["id"]
    response = await auth_client.get(f"/api/documents/{document_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == document_id
    assert body["chunk_count"] == 0
    assert body["chunks"] == []
    assert body["file_type"] == "pdf"


async def test_get_document_status(auth_client):
    upload = await _upload(auth_client)
    document_id = upload.json()["id"]
    response = await auth_client.get(f"/api/documents/{document_id}/status")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == document_id
    assert body["status"] == "uploaded"


async def test_get_missing_document_returns_404(auth_client):
    response = await auth_client.get("/api/documents/999999")
    assert response.status_code == 404


async def test_document_stats(auth_client):
    await _upload(auth_client)
    await _upload(auth_client)
    response = await auth_client.get("/api/documents/stats")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["by_status"]["uploaded"] == 2
    assert body["by_status"]["processed"] == 0
    assert len(body["recent"]) == 2


async def test_documents_are_scoped_to_owner(client):
    # User A uploads a document.
    reg_a = await client.post(
        "/api/auth/register",
        json={"email": "owner@example.com", "password": "password123"},
    )
    token_a = reg_a.json()["access_token"]
    upload = await client.post(
        "/api/documents/upload",
        files={"file": ("a.pdf", b"%PDF-1.4 a", "application/pdf")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    document_id = upload.json()["id"]

    # User B must not see or access it.
    reg_b = await client.post(
        "/api/auth/register",
        json={"email": "intruder@example.com", "password": "password123"},
    )
    token_b = reg_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    detail = await client.get(f"/api/documents/{document_id}", headers=headers_b)
    assert detail.status_code == 404

    listing = await client.get("/api/documents", headers=headers_b)
    assert listing.json()["total"] == 0
