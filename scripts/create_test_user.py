"""Create a test user against a running ContractIQ backend.

Uses only the Python standard library, so no extra packages are required.

    python scripts/create_test_user.py

Environment:
    CONTRACTIQ_API_URL   Backend base URL (default: http://localhost:8000)
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

API_URL = os.environ.get("CONTRACTIQ_API_URL", "http://localhost:8000").rstrip("/")

TEST_EMAIL = "test@contractiq.dev"
TEST_PASSWORD = "testpass123"


def post_json(path: str, payload: dict) -> dict:
    request = urllib.request.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    print(f"Creating test user at {API_URL} ...")
    try:
        result = post_json(
            "/api/auth/register",
            {"email": TEST_EMAIL, "password": TEST_PASSWORD},
        )
        print("  ✓ User created successfully.")
        print(f"  user id : {result['user']['id']}")
    except urllib.error.HTTPError as exc:
        if exc.code == 409:
            print("  • User already exists — nothing to do.")
        else:
            body = exc.read().decode("utf-8", errors="replace")
            print(f"  ✗ Registration failed ({exc.code}): {body}")
            raise SystemExit(1)
    except urllib.error.URLError as exc:
        print(f"  ✗ Could not reach the backend at {API_URL}: {exc.reason}")
        print("    Make sure the stack is running (docker compose up).")
        raise SystemExit(1)

    print()
    print("Test credentials:")
    print(f"  email    : {TEST_EMAIL}")
    print(f"  password : {TEST_PASSWORD}")


if __name__ == "__main__":
    main()
