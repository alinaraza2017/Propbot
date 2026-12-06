"""Sign-in request body (W-01)."""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Email and password entered on the login screen. Implements FR-13.4."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=200)
