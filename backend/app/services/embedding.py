"""Embedding generation (sentence-transformers) and Qdrant vector storage.

The embedding model and Qdrant client are loaded lazily so that importing this
module remains cheap for code paths (and tests) that do not need them.
"""
from __future__ import annotations

import uuid
from typing import Any

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

_model = None  # cached SentenceTransformer instance


# ── Embeddings ─────────────────────────────────────────────────


def get_embedding_model():
    """Load (once) and return the sentence-transformers model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model '%s'", settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Return a normalized embedding vector for each input text."""
    if not texts:
        return []
    model = get_embedding_model()
    vectors = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return [list(map(float, vec)) for vec in vectors]


def new_point_id() -> str:
    """Generate a fresh Qdrant point ID."""
    return str(uuid.uuid4())


# ── Qdrant vector store ────────────────────────────────────────


def get_qdrant_client():
    """Build a Qdrant client from configuration."""
    from qdrant_client import QdrantClient

    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


def ensure_collection(client=None):
    """Ensure the contract_chunks collection exists; return the client."""
    from qdrant_client.models import Distance, VectorParams

    client = client or get_qdrant_client()
    collection = settings.qdrant_collection
    existing = {c.name for c in client.get_collections().collections}
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(
                size=settings.embedding_dim, distance=Distance.COSINE
            ),
        )
        logger.info("Created Qdrant collection '%s'", collection)
    return client


def upsert_chunk_vectors(client, points: list[dict[str, Any]]) -> None:
    """Upsert chunk vectors into Qdrant.

    Each item in ``points`` is a dict with ``id``, ``vector`` and ``payload``.
    """
    if not points:
        return
    from qdrant_client.models import PointStruct

    structs = [
        PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"])
        for p in points
    ]
    client.upsert(collection_name=settings.qdrant_collection, points=structs)
    logger.info("Upserted %d vector(s) into Qdrant", len(structs))


def delete_document_vectors(document_id: int, client=None) -> None:
    """Delete all vectors belonging to a document (used on re-processing)."""
    from qdrant_client.models import (
        FieldCondition,
        Filter,
        FilterSelector,
        MatchValue,
    )

    client = client or get_qdrant_client()
    try:
        client.delete(
            collection_name=settings.qdrant_collection,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id),
                        )
                    ]
                )
            ),
        )
    except Exception as exc:  # noqa: BLE001 - best-effort cleanup
        logger.warning("Could not delete old vectors for doc %s: %s", document_id, exc)
