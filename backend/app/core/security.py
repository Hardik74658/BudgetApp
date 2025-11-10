"""Security helpers including password hashing and JWT handling."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Literal, Optional

import bcrypt
from fastapi import HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from .config import get_settings

TokenType = Literal["access", "refresh"]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def now_utc() -> datetime:
    """Return naive-aware UTC datetime used across the application."""

    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    """Safely hash a plaintext password."""

    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    """Constant-time verification for stored password hashes."""

    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_token(subject: str, token_type: TokenType, token_version: int, *, additional_claims: Optional[Dict[str, Any]] = None) -> str:
    """Create a signed JWT token for the given subject and type."""

    settings = get_settings()
    expiry_delta = (
        timedelta(minutes=settings.access_token_expire_minutes)
        if token_type == "access"
        else timedelta(days=settings.refresh_token_expire_days)
    )
    expire = now_utc() + expiry_delta
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "exp": expire,
        "ver": token_version,
        "iat": now_utc(),
    }
    if settings.token_audience:
        payload["aud"] = settings.token_audience
    if additional_claims:
        payload.update(additional_claims)
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_token(token: str, expected_type: TokenType | None = None) -> Dict[str, Any]:
    """Decode and validate a JWT token, enforcing type when provided."""

    settings = get_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"errorCode": "UNAUTHORIZED", "message": "Token is invalid or expired"},
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"], audience=settings.token_audience)
    except JWTError as exc:  # pragma: no cover - FastAPI handles detail response
        raise credentials_exception from exc

    if expected_type and payload.get("type") != expected_type:
        raise credentials_exception
    if "sub" not in payload:
        raise credentials_exception
    return payload
