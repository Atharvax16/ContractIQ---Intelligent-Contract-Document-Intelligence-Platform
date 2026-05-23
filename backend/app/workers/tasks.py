"""Celery tasks — the asynchronous document-processing pipeline."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from app.logging_config import get_logger
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.services import embedding as embedding_service
from app.services import ingestion, storage
from app.services.chunking import chunk_pages
from app.workers.celery_app import celery_app
from app.workers.db import worker_session

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.process_document", bind=True, max_retries=0)
def process_document(self, document_id: int) -> dict[str, Any]:  # noqa: ARG001
    """Celery entrypoint: parse, chunk, embed and index a document."""
    logger.info("Received process_document task for document id=%s", document_id)
    return run_document_pipeline(document_id)


def run_document_pipeline(
    document_id: int,
    session_factory: Callable = worker_session,
) -> dict[str, Any]:
    """Run the full ingestion pipeline for a single document.

    Exposed as a plain function (separate from the Celery decorator) so it can
    be unit-tested directly with a mocked session factory and mocked services.
    """
    with session_factory() as session:
        document = session.get(Document, document_id)
        if document is None:
            logger.error("Document id=%s not found; aborting pipeline", document_id)
            return {"document_id": document_id, "status": "missing"}

        try:
            document.status = DocumentStatus.processing
            document.error_message = None
            session.commit()

            # 1. Download the raw file from object storage.
            file_bytes = storage.download_bytes(document.file_path)

            # 2. Parse text page-by-page.
            pages = ingestion.parse_document(file_bytes, document.file_type)

            # 3. Chunk the text (paragraph-aware, overlapping).
            chunks = chunk_pages(pages)
            logger.info(
                "Document id=%s: %d page(s) -> %d chunk(s)",
                document_id,
                len(pages),
                len(chunks),
            )

            # 4. Generate embeddings for every chunk.
            vectors = embedding_service.embed_texts([c.content for c in chunks])

            # 5. Store vectors in Qdrant + build DB rows.
            client = embedding_service.ensure_collection()
            embedding_service.delete_document_vectors(document.id, client)

            points: list[dict[str, Any]] = []
            chunk_rows: list[DocumentChunk] = []
            for chunk, vector in zip(chunks, vectors):
                point_id = embedding_service.new_point_id()
                points.append(
                    {
                        "id": point_id,
                        "vector": vector,
                        "payload": {
                            "document_id": document.id,
                            "chunk_index": chunk.chunk_index,
                            "page_number": chunk.page_number,
                        },
                    }
                )
                chunk_rows.append(
                    DocumentChunk(
                        document_id=document.id,
                        chunk_index=chunk.chunk_index,
                        content=chunk.content,
                        page_number=chunk.page_number,
                        start_char=chunk.start_char,
                        end_char=chunk.end_char,
                        embedding_id=point_id,
                        chunk_metadata={
                            "token_estimate": chunk.token_estimate,
                            **chunk.metadata,
                        },
                    )
                )

            embedding_service.upsert_chunk_vectors(client, points)

            # 6. Persist chunks (replace any from a previous run) + finalize.
            for stale in (
                session.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document.id)
                .all()
            ):
                session.delete(stale)
            session.add_all(chunk_rows)

            document.page_count = len(pages)
            document.status = DocumentStatus.processed
            document.processed_at = datetime.now(timezone.utc)
            document.error_message = None
            session.commit()

            logger.info(
                "Document id=%s processed: %d chunk(s) indexed",
                document_id,
                len(chunk_rows),
            )
            return {
                "document_id": document_id,
                "status": DocumentStatus.processed.value,
                "pages": len(pages),
                "chunks": len(chunk_rows),
            }

        except Exception as exc:  # noqa: BLE001 - pipeline must record failure
            logger.exception("Document id=%s processing failed", document_id)
            session.rollback()
            failed = session.get(Document, document_id)
            if failed is not None:
                failed.status = DocumentStatus.failed
                failed.error_message = str(exc)[:1000]
                session.commit()
            return {
                "document_id": document_id,
                "status": DocumentStatus.failed.value,
                "error": str(exc),
            }
