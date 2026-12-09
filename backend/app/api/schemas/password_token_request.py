"""Body of the activation (W-04) and reset (W-03) forms."""

from pydantic import BaseModel, Field


class PasswordTokenRequest(BaseModel):
    """A signed link token and the new password. Implements FR-13.2, FR-13.6."""

    token: str = Field(min_length=1)
    password: str = Field(min_length=1, max_length=200)
