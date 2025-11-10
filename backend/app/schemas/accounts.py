"""Account resource schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

AccountType = Literal["cash", "bank", "wallet"]


class AccountCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    type: AccountType
    currency: str = Field(default="INR", min_length=3, max_length=3)
    opening_balance: float = 0.0


class AccountUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    type: Optional[AccountType] = None
    currency: Optional[str] = Field(default=None, min_length=3, max_length=3)
    balance: Optional[float] = None


class Account(BaseModel):
    id: str
    user_id: str
    name: str
    type: AccountType
    currency: str
    balance: float
    created_at: datetime
    updated_at: datetime
