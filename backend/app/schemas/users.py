"""User related schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if value.lower() == value or value.upper() == value:
            raise ValueError("Password must include both uppercase and lowercase characters")
        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one digit")
        return value


class UserPublic(UserBase):
    id: str
    created_at: datetime
    providers: list[str] = Field(default_factory=list)


class UserInDB(UserPublic):
    hashed_password: Optional[str] = None
    google_sub: Optional[str] = None
    token_version: int = 1
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
