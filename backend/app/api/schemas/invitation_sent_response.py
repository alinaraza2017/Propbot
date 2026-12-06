"""Result of an invitation or resend."""

from datetime import datetime

from pydantic import BaseModel

from app.api.schemas.user_response import UserResponse


class InvitationSentResponse(BaseModel):
    """The pending user and when the activation link expires. Implements FR-13.2."""

    user: UserResponse
    expires_at: datetime
