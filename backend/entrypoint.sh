#!/bin/sh
set -e

echo "[entrypoint] Waiting for PostgreSQL to accept connections..."
until python -c "import socket; socket.create_connection(('postgres', 5432), timeout=2)" 2>/dev/null; do
  echo "[entrypoint] postgres not ready yet, retrying in 2s..."
  sleep 2
done
echo "[entrypoint] PostgreSQL is up."

echo "[entrypoint] Applying database migrations (alembic upgrade head)..."
alembic upgrade head

echo "[entrypoint] Starting FastAPI server on :8000"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
