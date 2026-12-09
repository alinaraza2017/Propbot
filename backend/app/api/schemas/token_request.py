"""Body carrying only a signed link token (W-04 lookup)."""

from pydantic import BaseModel, Field


class TokenRequest(BaseModel):
    """A signed invitation token sent in the body so it never appears in request logs. Implements FR-13.2."""

    token: str = Field(min_length=1)
