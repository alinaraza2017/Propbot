"""Sign-in, current user, activation and password reset endpoints (Module 13)."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_auth_service, get_current_user, limit_auth_requests
from app.api.schemas.current_user_response import CurrentUserResponse
from app.api.schemas.forgot_password_request import ForgotPasswordRequest
from app.api.schemas.invitation_response import InvitationResponse
from app.api.schemas.login_request import LoginRequest
from app.api.schemas.message_response import MessageResponse
from app.api.schemas.password_token_request import PasswordTokenRequest
from app.api.schemas.session_response import SessionResponse
from app.api.schemas.token_request import TokenRequest
from app.domain.user import User
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])

_RESET_SENT = "If an active account uses this address, a reset link valid for 1 hour has been sent."


@router.post("/login", response_model=SessionResponse, dependencies=[Depends(limit_auth_requests)])
def login(body: LoginRequest, auth_service: AuthService = Depends(get_auth_service)) -> SessionResponse:
    """Sign in and receive a 24-hour token. Implements FR-13.4, SEC-7, SEC-8."""
    return SessionResponse.of(auth_service.login(body.email.lower(), body.password))


@router.get("/me", response_model=CurrentUserResponse)
def current_user(user: User = Depends(get_current_user)) -> CurrentUserResponse:
    """Return the signed-in user and the permissions of their role. Implements FR-13.1, FR-13.4."""
    return CurrentUserResponse.of(user)


@router.post("/forgot-password", response_model=MessageResponse, dependencies=[Depends(limit_auth_requests)])
def forgot_password(
    body: ForgotPasswordRequest, auth_service: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    """Email a 1-hour reset link; the answer never reveals whether the address exists. Implements FR-13.6."""
    auth_service.request_password_reset(body.email.lower())
    return MessageResponse(message=_RESET_SENT)


@router.post("/reset-password", response_model=MessageResponse, dependencies=[Depends(limit_auth_requests)])
def reset_password(
    body: PasswordTokenRequest, auth_service: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    """Set a new password from a signed, unused reset link. Implements FR-13.6, SEC-4."""
    auth_service.reset_password(body.token, body.password)
    return MessageResponse(message="Your password has been changed. You can now sign in.")


@router.post("/invitation", response_model=InvitationResponse, dependencies=[Depends(limit_auth_requests)])
def invitation(body: TokenRequest, auth_service: AuthService = Depends(get_auth_service)) -> InvitationResponse:
    """Check an activation link and return who it is for (W-04). Implements FR-13.2."""
    user, organisation_name = auth_service.invitation(body.token)
    return InvitationResponse(name=user.name, email=user.email, organisation_name=organisation_name)


@router.post("/activate", response_model=MessageResponse, dependencies=[Depends(limit_auth_requests)])
def activate(body: PasswordTokenRequest, auth_service: AuthService = Depends(get_auth_service)) -> MessageResponse:
    """Set the first password within 48 hours of the invitation. Implements FR-13.2."""
    auth_service.activate(body.token, body.password)
    return MessageResponse(message="Your account is active. You can now sign in.")
