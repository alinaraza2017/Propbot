"""Row of the user management table (W-36)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.domain.role import Role
from app.domain.user import User

UserStatus = Literal["active", "pending", "deactivated"]


class UserResponse(BaseModel):
    """Name, email, role, account state and last sign-in of a user. Implements FR-13.1, FR-13.2, FR-13.5."""

    user_id: uuid.UUID
    name: str
    email: str
    role: Role
    status: UserStatus
    last_active_at: datetime | None

    @classmethod
    def of(cls, user: User, last_active_at: datetime | None = None) -> "UserResponse":
        """Build the row; the state follows Figure 3.47."""
        status: UserStatus = "pending" if user.is_pending else ("active" if user.is_active else "deactivated")
        return cls(
            user_id=user.user_id,
            name=user.name,
            email=user.email,
            role=user.role,
            status=status,
            last_active_at=last_active_at,
        )
