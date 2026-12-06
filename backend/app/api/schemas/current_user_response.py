"""The signed-in user as the web app needs it."""

import uuid

from pydantic import BaseModel

from app.domain.role import Role
from app.domain.role_permissions import ROLE_PERMISSIONS
from app.domain.user import User


class CurrentUserResponse(BaseModel):
    """Identity, role and permissions that drive the role-based sidebar. Implements FR-13.1."""

    user_id: uuid.UUID
    name: str
    email: str
    role: Role
    org_id: uuid.UUID | None
    permissions: list[str]

    @classmethod
    def of(cls, user: User) -> "CurrentUserResponse":
        """Build the response from the user entity."""
        return cls(
            user_id=user.user_id,
            name=user.name,
            email=user.email,
            role=user.role,
            org_id=user.org_id,
            permissions=sorted(permission.value for permission in ROLE_PERMISSIONS[user.role]),
        )
