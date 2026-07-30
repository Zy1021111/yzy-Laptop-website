from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None
    request_id: UUID | str


class ErrorResponse(BaseModel):
    error: ErrorBody
