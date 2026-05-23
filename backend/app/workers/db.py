"""Synchronous SQLAlchemy session for the Celery worker.

The worker runs blocking tasks, so a regular synchronous engine (psycopg2) is
simpler and more robust than sharing the API's async engine across event loops.
The engine is created lazily so importing this module never requires the
psycopg2 driver to be installed (handy for the test suite).
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

_engine = None
_SessionFactory: sessionmaker | None = None


def _get_session_factory() -> sessionmaker:
    global _engine, _SessionFactory
    if _SessionFactory is None:
        _engine = create_engine(
            settings.sync_database_url,
            pool_pre_ping=True,
            future=True,
        )
        _SessionFactory = sessionmaker(
            bind=_engine, expire_on_commit=False, class_=Session
        )
    return _SessionFactory


@contextmanager
def worker_session() -> Iterator[Session]:
    """Yield a synchronous DB session scoped to a single worker task."""
    session = _get_session_factory()()
    try:
        yield session
    finally:
        session.close()
