"""Document and chunk request/response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import DocumentStatus, FileType


class DocumentResponse(BaseModel):
    """Summary representation of a document."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    original_filename: str
    file_type: FileType
    file_size: int
    file_path: str
    status: DocumentStatus
    page_count: Optional[int] = None
    error_message: Optional[str] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None


class ChunkResponse(BaseModel):
    """A single extracted document chunk."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    chunk_index: int
    content: str
    page_number: int
    start_char: int
    end_char: int
    embedding_id: Optional[str] = None
    chunk_metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentDetailResponse(DocumentResponse):
    """Full document representation including extracted chunks."""

    chunk_count: int
    chunks: list[ChunkResponse]


class DocumentListResponse(BaseModel):
    """Paginated list of documents."""

    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    pages: int


class DocumentStatusResponse(BaseModel):
    """Lightweight processing-status payload used by the frontend poller."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: DocumentStatus
    page_count: Optional[int] = None
    error_message: Optional[str] = None


class UploadResponse(BaseModel):
    """Returned immediately after a successful upload."""

    id: int
    status: DocumentStatus
    filename: str
    original_filename: str
    message: str = "Document uploaded; processing started."


class DocumentStatsResponse(BaseModel):
    """Aggregate dashboard statistics."""

    total: int
    by_status: dict[str, int]
    recent: list[DocumentResponse]
