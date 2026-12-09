"""Invite user form (W-37)."""

from pydantic import BaseModel, EmailStr, Field

from app.domain.role import Role


class InviteUserRequest(BaseModel):
    """Name, email and role of the person to invite. Implements FR-13.2."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    role: Role
