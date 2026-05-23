"""Shared FastAPI dependencies (authentication, current user)."""
from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.security import decode_access_token

# tokenUrl is relative; it powers the "Authorize" button in /docs.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_prefix.lstrip('/')}/auth/login",
    auto_error=True,
)

_CREDENTIALS_EXC = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve the authenticated user from the bearer token."""
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        if subject is None:
            raise _CREDENTIALS_EXC
        user_id = int(subject)
    except (jwt.PyJWTError, ValueError, TypeError):
        raise _CREDENTIALS_EXC

    user = await db.get(User, user_id)
    if user is None:
        raise _CREDENTIALS_EXC
    return user
