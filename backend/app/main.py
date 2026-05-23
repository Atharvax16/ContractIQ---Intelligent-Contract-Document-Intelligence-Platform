"""FastAPI application entrypoint for ContractIQ."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, documents
from app.config import settings
from app.logging_config import configure_logging, get_logger
from app.schemas.common import HealthResponse
from app.services import storage

configure_logging()
logger = get_logger(__name__)

API_VERSION = "0.1.0"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Application startup/shutdown hooks."""
    logger.info(
        "Starting %s API v%s (env=%s)", settings.app_name, API_VERSION, settings.app_env
    )
    # Best-effort: ensure the object-storage bucket exists. Don't crash startup
    # if MinIO is briefly unavailable — the upload endpoint retries this.
    try:
        await run_in_threadpool(storage.ensure_bucket)
        logger.info("Object storage bucket '%s' is ready", settings.minio_bucket)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not verify object-storage bucket at startup: %s", exc)
    yield
    logger.info("Shutting down %s API", settings.app_name)


app = FastAPI(
    title="ContractIQ API",
    description="Intelligent Contract & Document Intelligence Platform — Phase 1",
    version=API_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(documents.router, prefix=settings.api_prefix)


@app.get(
    f"{settings.api_prefix}/health",
    response_model=HealthResponse,
    tags=["health"],
)
async def health_check() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse(
        status="ok", service=settings.app_name, version=API_VERSION
    )


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    """Root endpoint with a pointer to the API docs."""
    return {"service": settings.app_name, "docs": "/docs", "health": f"{settings.api_prefix}/health"}
