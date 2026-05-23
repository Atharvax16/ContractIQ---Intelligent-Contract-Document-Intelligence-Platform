"""Celery application instance (Redis broker + result backend)."""
from __future__ import annotations

from celery import Celery

from app.config import settings
from app.logging_config import configure_logging

configure_logging()

celery_app = Celery(
    "contractiq",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_max_tasks_per_child=50,
)
