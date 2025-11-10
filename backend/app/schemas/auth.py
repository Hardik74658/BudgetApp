"""Authentication schemas and responses."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field

from .users import UserPublic


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=1024)


class GoogleOAuthRequest(BaseModel):
    credential: str = Field(min_length=10, description="Google ID token returned from the client")


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    type: Literal["access", "refresh"]
    exp: datetime
    ver: int
    aud: Optional[str] = None


class AuthResponse(BaseModel):
    user: UserPublic
    tokens: TokenPair


class LogoutResponse(BaseModel):
    revoked: bool = True


class OAuthProviderConfig(BaseModel):
    google_client_id: Optional[str]
    redirect_uri: Optional[str]
