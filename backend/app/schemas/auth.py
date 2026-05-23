"""Authentication request/response schemas."""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.user import UserRole

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    """Payload for creating a new account."""

    email: str = Field(..., max_length=320, examples=["user@example.com"])
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.admin

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not _EMAIL_RE.match(value):
            raise ValueError("invalid email address")
        return value


class LoginRequest(BaseModel):
    """Payload for obtaining an access token."""

    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    """Public representation of a user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: UserRole
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT issued on successful register/login."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
