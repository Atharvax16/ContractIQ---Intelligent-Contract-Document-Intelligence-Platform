# ContractIQ — Intelligent Contract & Document Intelligence Platform

AI-powered platform for managing, searching, understanding, and drafting contracts.
This repository currently implements **Phase 1 — Foundation**.

## What Phase 1 delivers

Open the app → register → upload a PDF/DOCX contract → the system parses it,
chunks it, generates embeddings, and stores everything → the document appears in
a list with metadata → click through to see the extracted chunks.

## Architecture (Phase 1 slice)

| Layer        | Tech                                                              |
|--------------|-------------------------------------------------------------------|
| Frontend     | Next.js 14 (App Router), TypeScript, Tailwind CSS                 |
| Backend API  | FastAPI, async SQLAlchemy (asyncpg), Pydantic v2, JWT auth        |
| Async worker | Celery + Redis — document parsing / chunking / embedding pipeline |
| Database     | PostgreSQL 16                                                     |
| Vector store | Qdrant (`contract_chunks` collection, 384-dim, cosine)           |
| Object store | MinIO (S3-compatible, `contracts` bucket)                         |
| Embeddings   | sentence-transformers `all-MiniLM-L6-v2`                          |

## Quick start

```bash
# 1. Copy environment defaults (a working .env is already included)
cp .env.example .env        # optional — .env ships with dev defaults

# 2. Build & start everything
docker compose up --build
```

Wait for the backend to log `Application startup complete` and the frontend to
log `Ready`. First build downloads the embedding model and Python/Node deps, so
it can take several minutes.

Then open:

| URL                          | What                                  |
|------------------------------|---------------------------------------|
| http://localhost:3000        | ContractIQ web app                    |
| http://localhost:8000/docs   | FastAPI interactive API docs          |
| http://localhost:8000/api/health | Backend health check              |
| http://localhost:9001        | MinIO console (minioadmin/minioadmin) |
| http://localhost:6333/dashboard | Qdrant dashboard                   |

### End-to-end flow

1. Go to http://localhost:3000 → **Register** an account.
2. Navigate to **Upload**, drag in a PDF or DOCX contract (max 50 MB).
3. You are redirected to the document detail page; status polls every 2 s.
4. When status flips to **processed**, the extracted chunks appear.

## Services & ports

| Service        | Port(s)      |
|----------------|--------------|
| frontend       | 3000         |
| backend        | 8000         |
| postgres       | 5432         |
| qdrant         | 6333 / 6334  |
| redis          | 6379         |
| minio          | 9000 / 9001  |
| celery_worker  | —            |

## Backend tests

```bash
# Inside Docker (no local Python setup needed)
docker compose run --rm backend pytest -v

# Or locally
cd backend
python -m venv .venv && .venv/Scripts/activate   # Windows
pip install -r requirements-dev.txt
pytest -v
```

## Seed data & sample contracts

```bash
# Generate sample contract PDFs into ./samples
python scripts/generate_samples.py

# Create a test user (requires the stack running)
python scripts/create_test_user.py
```

## Project layout

```
contractiq/
├── docker-compose.yml
├── .env.example / .env
├── backend/          FastAPI app, Celery worker, Alembic migrations, tests
├── frontend/         Next.js 14 App Router UI
├── scripts/          Seed + sample-generation utilities
└── samples/          Generated sample contracts
```

## Notes on additions beyond the literal spec

- `GET /api/documents/stats` — dashboard summary endpoint (counts by status).
- `Document.error_message` column — stores the failure reason when processing fails.
