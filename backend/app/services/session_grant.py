"""Result of a successful sign-in (FR-13.4)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.user import User


@dataclass(frozen=True)
class SessionGrant:
    """The signed 24-hour access token, its expiry and the signed-in user. Implements FR-13.4."""

    access_token: str
    expires_at: datetime
    user: User
