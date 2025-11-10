"""Common reusable schema fragments."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class ErrorModel(BaseModel):
    errorCode: str
    message: str
    details: Optional[dict[str, Any]] = None
