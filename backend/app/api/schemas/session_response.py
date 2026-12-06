"""Sign-in response body."""

from datetime import datetime

from pydantic import BaseModel

from app.api.schemas.current_user_response import CurrentUserResponse
from app.services.session_grant import SessionGrant


class SessionResponse(BaseModel):
    """The 24-hour bearer token and the signed-in user. Implements FR-13.4."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: CurrentUserResponse

    @classmethod
    def of(cls, grant: SessionGrant) -> "SessionResponse":
        """Build the response from a session grant."""
        return cls(
            access_token=grant.access_token, expires_at=grant.expires_at, user=CurrentUserResponse.of(grant.user)
        )
