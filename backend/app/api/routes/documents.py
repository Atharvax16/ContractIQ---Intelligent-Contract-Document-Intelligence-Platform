"""Document routes: upload, list, detail, status and dashboard stats."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.config import settings
from app.database import get_db
from app.logging_config import get_logger
from app.models.document import Document, DocumentChunk, DocumentStatus, FileType
from app.models.user import User
from app.schemas.document import (
    ChunkResponse,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentStatsResponse,
    DocumentStatusResponse,
    UploadResponse,
)
from app.services import storage

router = APIRouter(prefix="/documents", tags=["documents"])
logger = get_logger(__name__)

_EXTENSION_TO_TYPE: dict[str, FileType] = {
    ".pdf": FileType.pdf,
    ".docx": FileType.docx,
}
_CONTENT_TYPE: dict[FileType, str] = {
    FileType.pdf: "application/pdf",
    FileType.docx: (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
}
_SORTABLE_COLUMNS = {
    "uploaded_at": Document.uploaded_at,
    "original_filename": Document.original_filename,
    "file_size": Document.file_size,
    "status": Document.status,
    "page_count": Document.page_count,
}


def dispatch_processing(document_id: int) -> None:
    """Queue the async processing task on Celery.

    Isolated into its own function so tests can patch it without a live broker.
    """
    from app.workers.celery_app import celery_app

    celery_app.send_task(
        "app.workers.tasks.process_document", args=[document_id]
    )


@router.post(
    "/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED
)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UploadResponse:
    """Upload a PDF/DOCX contract and start async processing."""
    original_name = file.filename or "upload"
    extension = Path(original_name).suffix.lower()

    if extension not in _EXTENSION_TO_TYPE:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file type. Only PDF and DOCX files are accepted.",
        )
    file_type = _EXTENSION_TO_TYPE[extension]

    data = await file.read()
    size = len(data)
    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if size > settings.max_upload_size:
        limit_mb = settings.max_upload_size // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {limit_mb} MB upload limit.",
        )

    stored_name = f"{uuid.uuid4().hex}{extension}"
    storage_key = f"{current_user.id}/{stored_name}"

    try:
        await run_in_threadpool(storage.ensure_bucket)
        await run_in_threadpool(
            storage.upload_bytes, storage_key, data, _CONTENT_TYPE[file_type]
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to store uploaded file")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not store the uploaded file. Please try again.",
        ) from exc

    document = Document(
        user_id=current_user.id,
        filename=stored_name,
        original_filename=original_name,
        file_type=file_type,
        file_size=size,
        file_path=storage_key,
        status=DocumentStatus.uploaded,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    try:
        await run_in_threadpool(dispatch_processing, document.id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to dispatch processing task for doc %s", document.id)
        document.status = DocumentStatus.failed
        document.error_message = "Could not queue processing task."
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Document stored but processing could not be queued.",
        ) from exc

    logger.info(
        "User %s uploaded document id=%s (%s, %d bytes)",
        current_user.id,
        document.id,
        file_type.value,
        size,
    )
    return UploadResponse(
        id=document.id,
        status=document.status,
        filename=stored_name,
        original_filename=original_name,
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status_filter: DocumentStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("uploaded_at"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
) -> DocumentListResponse:
    """Return a paginated, filterable, sortable list of the user's documents."""
    filters = [Document.user_id == current_user.id]
    if status_filter is not None:
        filters.append(Document.status == status_filter)

    total = (
        await db.scalar(
            select(func.count()).select_from(Document).where(*filters)
        )
    ) or 0

    sort_column = _SORTABLE_COLUMNS.get(sort_by, Document.uploaded_at)
    ordering = sort_column.asc() if sort_dir == "asc" else sort_column.desc()

    rows = (
        await db.scalars(
            select(Document)
            .where(*filters)
            .order_by(ordering)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    pages = (total + page_size - 1) // page_size if total else 0
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/stats", response_model=DocumentStatsResponse)
async def document_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentStatsResponse:
    """Return dashboard summary stats for the current user."""
    by_status: dict[str, int] = {s.value: 0 for s in DocumentStatus}
    result = await db.execute(
        select(Document.status, func.count())
        .where(Document.user_id == current_user.id)
        .group_by(Document.status)
    )
    total = 0
    for status_value, count in result.all():
        key = getattr(status_value, "value", str(status_value))
        by_status[key] = count
        total += count

    recent = (
        await db.scalars(
            select(Document)
            .where(Document.user_id == current_user.id)
            .order_by(Document.uploaded_at.desc())
            .limit(5)
        )
    ).all()

    return DocumentStatsResponse(
        total=total,
        by_status=by_status,
        recent=[DocumentResponse.model_validate(row) for row in recent],
    )


async def _get_owned_document(
    document_id: int, db: AsyncSession, current_user: User
) -> Document:
    """Fetch a document, enforcing ownership; raise 404 otherwise."""
    document = await db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found."
        )
    return document


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentDetailResponse:
    """Return a document with its extracted chunks."""
    document = await _get_owned_document(document_id, db, current_user)
    chunks = (
        await db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        )
    ).all()

    summary = DocumentResponse.model_validate(document)
    return DocumentDetailResponse(
        **summary.model_dump(),
        chunk_count=len(chunks),
        chunks=[ChunkResponse.model_validate(chunk) for chunk in chunks],
    )


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentStatusResponse:
    """Return the lightweight processing status of a document (used by polling)."""
    document = await _get_owned_document(document_id, db, current_user)
    return DocumentStatusResponse.model_validate(document)
