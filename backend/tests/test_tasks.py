"""Tests for the Celery document-processing pipeline.

The pipeline's external dependencies (object storage, document parsing,
embeddings, Qdrant) are mocked; only the orchestration + DB writes are
exercised, against an in-memory synchronous SQLite database.
"""
from __future__ import annotations

from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.base import Base
from app.models.document import Document, DocumentChunk, DocumentStatus, FileType
from app.models.user import User
from app.services.chunking import ParsedPage
from app.workers import tasks


@pytest.fixture
def sync_db():
    """A synchronous in-memory SQLite session factory (context manager)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_local = sessionmaker(bind=engine, expire_on_commit=False, class_=Session)

    @contextmanager
    def factory():
        session = session_local()
        try:
            yield session
        finally:
            session.close()

    yield factory
    engine.dispose()


def _seed_document(factory, file_type: FileType = FileType.pdf) -> int:
    """Insert a user + an uploaded document; return the document id."""
    with factory() as session:
        user = User(email="worker@example.com", hashed_password="hashed")
        session.add(user)
        session.commit()
        document = Document(
            user_id=user.id,
            filename="stored.pdf",
            original_filename="contract.pdf",
            file_type=file_type,
            file_size=1234,
            file_path=f"{user.id}/stored.pdf",
            status=DocumentStatus.uploaded,
        )
        session.add(document)
        session.commit()
        return document.id


def _mock_pipeline_services(monkeypatch):
    """Replace every external pipeline dependency with a lightweight stub."""
    monkeypatch.setattr(tasks.storage, "download_bytes", lambda key: b"fake-bytes")
    monkeypatch.setattr(
        tasks.ingestion,
        "parse_document",
        lambda data, file_type: [
            ParsedPage(1, "Clause one is here.\n\nClause two follows after.")
        ],
    )
    monkeypatch.setattr(
        tasks.embedding_service,
        "embed_texts",
        lambda texts: [[0.05] * 384 for _ in texts],
    )
    monkeypatch.setattr(
        tasks.embedding_service, "ensure_collection", lambda client=None: "qdrant-stub"
    )
    monkeypatch.setattr(
        tasks.embedding_service,
        "delete_document_vectors",
        lambda document_id, client=None: None,
    )
    monkeypatch.setattr(
        tasks.embedding_service, "upsert_chunk_vectors", lambda client, points: None
    )


def test_pipeline_processes_document_successfully(sync_db, monkeypatch):
    document_id = _seed_document(sync_db)
    _mock_pipeline_services(monkeypatch)

    result = tasks.run_document_pipeline(document_id, session_factory=sync_db)

    assert result["status"] == "processed"
    assert result["pages"] == 1
    assert result["chunks"] >= 1

    with sync_db() as session:
        document = session.get(Document, document_id)
        assert document.status == DocumentStatus.processed
        assert document.page_count == 1
        assert document.processed_at is not None
        assert document.error_message is None

        chunks = (
            session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .all()
        )
        assert len(chunks) >= 1
        assert all(chunk.embedding_id for chunk in chunks)
        assert all(
            chunk.chunk_metadata.get("token_estimate", 0) > 0 for chunk in chunks
        )


def test_pipeline_marks_document_failed_on_error(sync_db, monkeypatch):
    document_id = _seed_document(sync_db)

    def explode(key):
        raise RuntimeError("object storage unreachable")

    monkeypatch.setattr(tasks.storage, "download_bytes", explode)

    result = tasks.run_document_pipeline(document_id, session_factory=sync_db)

    assert result["status"] == "failed"
    assert "object storage unreachable" in result["error"]

    with sync_db() as session:
        document = session.get(Document, document_id)
        assert document.status == DocumentStatus.failed
        assert document.error_message
        assert "unreachable" in document.error_message


def test_pipeline_handles_missing_document(sync_db):
    result = tasks.run_document_pipeline(123456, session_factory=sync_db)
    assert result["status"] == "missing"


def test_pipeline_is_idempotent_on_reprocessing(sync_db, monkeypatch):
    document_id = _seed_document(sync_db)
    _mock_pipeline_services(monkeypatch)

    first = tasks.run_document_pipeline(document_id, session_factory=sync_db)
    second = tasks.run_document_pipeline(document_id, session_factory=sync_db)

    assert first["status"] == second["status"] == "processed"
    with sync_db() as session:
        chunks = (
            session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .all()
        )
        # Re-processing replaces chunks rather than duplicating them.
        assert len(chunks) == second["chunks"]
