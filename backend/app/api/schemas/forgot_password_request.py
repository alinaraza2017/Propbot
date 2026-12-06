"""Password reset request body (W-02)."""

from pydantic import BaseModel, EmailStr


class ForgotPasswordRequest(BaseModel):
    """Email address that should receive the reset link. Implements FR-13.6."""

    email: EmailStr
