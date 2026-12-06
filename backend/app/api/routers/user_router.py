"""User management endpoints of the Org Admin (Module 13)."""

import uuid

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_user_service
from app.api.schemas.invitation_sent_response import InvitationSentResponse
from app.api.schemas.invite_user_request import InviteUserRequest
from app.api.schemas.user_response import UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def list_users(service: UserService = Depends(get_user_service)) -> list[UserResponse]:
    """Users of the organisation with role, state and last sign-in (W-36). Implements FR-13.1."""
    return [UserResponse.of(user, last_active_at) for user, last_active_at in service.list_users()]


@router.post("/invitations", response_model=InvitationSentResponse, status_code=status.HTTP_201_CREATED)
def invite_user(body: InviteUserRequest, service: UserService = Depends(get_user_service)) -> InvitationSentResponse:
    """Invite a user by email with a 48-hour activation link (W-37). Implements FR-13.2."""
    user, expires_at = service.invite(body.email.lower(), body.name, body.role)
    return InvitationSentResponse(user=UserResponse.of(user), expires_at=expires_at)


@router.post("/{user_id}/invitation", response_model=InvitationSentResponse)
def resend_invitation(user_id: uuid.UUID, service: UserService = Depends(get_user_service)) -> InvitationSentResponse:
    """Send a new activation link and invalidate the previous one. Implements FR-13.2."""
    user, expires_at = service.resend_invitation(user_id)
    return InvitationSentResponse(user=UserResponse.of(user), expires_at=expires_at)


@router.post("/{user_id}/deactivation", response_model=UserResponse)
def deactivate_user(user_id: uuid.UUID, service: UserService = Depends(get_user_service)) -> UserResponse:
    """Deactivate a user; every token of theirs is rejected on its next use (W-38). Implements FR-13.5."""
    return UserResponse.of(service.deactivate(user_id))
