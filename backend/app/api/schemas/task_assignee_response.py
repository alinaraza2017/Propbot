"""A user a task can be assigned to (W-45)."""

import uuid

from pydantic import BaseModel

from app.domain.role import Role
from app.domain.user import User


class TaskAssigneeResponse(BaseModel):
    """Name and role of an active engineer or Org Admin. Implements FR-17.2."""

    user_id: uuid.UUID
    name: str
    role: Role

    @classmethod
    def of(cls, user: User) -> "TaskAssigneeResponse":
        """Build the response from the user."""
        return cls(user_id=user.user_id, name=user.name, role=user.role)
