"""SQLAlchemy ORM models.

Importing this package registers every model on ``Base.metadata`` so that
Alembic autogeneration and ``create_all`` (used in tests) see all tables.
"""
from app.models.base import Base
from app.models.document import Document, DocumentChunk, DocumentStatus, FileType
from app.models.user import User, UserRole

__all__ = [
    "Base",
    "User",
    "UserRole",
    "Document",
    "DocumentChunk",
    "DocumentStatus",
    "FileType",
]
