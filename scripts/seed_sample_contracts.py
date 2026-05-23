"""Seed a running ContractIQ instance with the sample contracts.

Generates the sample PDFs (if missing), ensures a test user exists, then
uploads every sample contract through the API. Standard library only.

    python scripts/seed_sample_contracts.py

Environment:
    CONTRACTIQ_API_URL   Backend base URL (default: http://localhost:8000)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
SAMPLES_DIR = os.path.join(PROJECT_ROOT, "samples")

sys.path.insert(0, SCRIPT_DIR)
import generate_samples  # noqa: E402

API_URL = os.environ.get("CONTRACTIQ_API_URL", "http://localhost:8000").rstrip("/")
TEST_EMAIL = "test@contractiq.dev"
TEST_PASSWORD = "testpass123"


def post_json(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def upload_file(path: str, token: str) -> dict:
    """Upload a file via multipart/form-data (hand-built, stdlib only)."""
    boundary = f"----contractiq{uuid.uuid4().hex}"
    filename = os.path.basename(path)
    with open(path, "rb") as handle:
        file_bytes = handle.read()

    body = b"".join(
        [
            f"--{boundary}\r\n".encode(),
            (
                f'Content-Disposition: form-data; name="file"; '
                f'filename="{filename}"\r\n'
            ).encode(),
            b"Content-Type: application/pdf\r\n\r\n",
            file_bytes,
            f"\r\n--{boundary}--\r\n".encode(),
        ]
    )
    request = urllib.request.Request(
        f"{API_URL}/api/documents/upload",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def get_token() -> str:
    """Register the test user (or log in if it already exists) and return a token."""
    try:
        result = post_json(
            "/api/auth/register",
            {"email": TEST_EMAIL, "password": TEST_PASSWORD},
        )
        print("  ✓ Test user created.")
        return result["access_token"]
    except urllib.error.HTTPError as exc:
        if exc.code != 409:
            raise
        print("  • Test user already exists — logging in.")
        result = post_json(
            "/api/auth/login",
            {"email": TEST_EMAIL, "password": TEST_PASSWORD},
        )
        return result["access_token"]


def main() -> None:
    # 1. Ensure sample PDFs exist.
    existing = [
        f for f in os.listdir(SAMPLES_DIR) if f.endswith(".pdf")
    ] if os.path.isdir(SAMPLES_DIR) else []
    if not existing:
        print("Generating sample contracts ...")
        generate_samples.generate_all(SAMPLES_DIR)
    sample_paths = sorted(
        os.path.join(SAMPLES_DIR, f)
        for f in os.listdir(SAMPLES_DIR)
        if f.endswith(".pdf")
    )

    # 2. Authenticate.
    print(f"Seeding {API_URL} ...")
    try:
        token = get_token()
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        print(f"  ✗ Could not reach the backend at {API_URL}: {reason}")
        print("    Make sure the stack is running (docker compose up).")
        raise SystemExit(1)

    # 3. Upload each sample contract.
    print(f"Uploading {len(sample_paths)} sample contract(s) ...")
    for path in sample_paths:
        try:
            result = upload_file(path, token)
            print(
                f"  ✓ {os.path.basename(path)} -> document id "
                f"{result['id']} ({result['status']})"
            )
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            print(f"  ✗ {os.path.basename(path)} failed ({exc.code}): {body}")

    print()
    print("Done. Open http://localhost:3000 and sign in with:")
    print(f"  email    : {TEST_EMAIL}")
    print(f"  password : {TEST_PASSWORD}")


if __name__ == "__main__":
    main()
