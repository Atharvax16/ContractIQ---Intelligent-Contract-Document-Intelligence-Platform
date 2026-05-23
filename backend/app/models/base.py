"""Declarative base for all SQLAlchemy ORM models."""
from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base. ``Base.metadata`` drives Alembic migrations."""

    pass
