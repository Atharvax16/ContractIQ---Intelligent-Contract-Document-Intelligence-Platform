"""Tests for authentication: register, login, token validation, health."""
from __future__ import annotations

import pytest


async def test_health_check(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "ContractIQ"


async def test_register_success(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "supersecret"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["role"] == "admin"


async def test_register_normalizes_email(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "  MixedCase@Example.COM ", "password": "supersecret"},
    )
    assert response.status_code == 201
    assert response.json()["user"]["email"] == "mixedcase@example.com"


async def test_register_duplicate_email(client):
    payload = {"email": "bob@example.com", "password": "supersecret"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


async def test_register_rejects_invalid_email(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "supersecret"},
    )
    assert response.status_code == 422


async def test_register_rejects_short_password(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "carol@example.com", "password": "short"},
    )
    assert response.status_code == 422


async def test_login_success(client):
    await client.post(
        "/api/auth/register",
        json={"email": "dave@example.com", "password": "supersecret"},
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "dave@example.com", "password": "supersecret"},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


async def test_login_wrong_password(client):
    await client.post(
        "/api/auth/register",
        json={"email": "erin@example.com", "password": "supersecret"},
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "erin@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


async def test_login_unknown_user(client):
    response = await client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "supersecret"},
    )
    assert response.status_code == 401


async def test_me_with_valid_token(client):
    register = await client.post(
        "/api/auth/register",
        json={"email": "frank@example.com", "password": "supersecret"},
    )
    token = register.json()["access_token"]
    response = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "frank@example.com"


async def test_me_without_token(client):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


async def test_me_with_invalid_token(client):
    response = await client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not.a.real.token"}
    )
    assert response.status_code == 401
