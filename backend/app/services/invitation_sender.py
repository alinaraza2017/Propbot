"""Issues and emails 48-hour activation links (FR-13.2)."""

from datetime import datetime

from app.core.settings import Settings
from app.domain.user import User
from app.infrastructure.notification_service import NotificationService
from app.security.jwt_service import JwtService
from app.security.token_type import TokenType


class InvitationSender:
    """Signs the invitation token of a pending user and emails the activation link. Implements FR-13.2."""

    def __init__(self, jwt_service: JwtService, notifications: NotificationService, settings: Settings) -> None:
        """Keep the token issuer, the email channel and the public address of the web app."""
        self._jwt_service = jwt_service
        self._notifications = notifications
        self._base_url = settings.public_base_url.rstrip("/")
        self._hours = settings.invitation_token_hours

    def send(self, user: User, organisation_name: str) -> datetime:
        """Email the activation link to `user` and return when it expires."""
        token, expires_at = self._jwt_service.issue(user, TokenType.INVITATION)
        body = (
            f"Hello {user.name},\n\nYou have been invited to the PropBot workspace of {organisation_name}.\n"
            f"Set your password here within {self._hours} hours:\n\n{self._base_url}/activate?token={token}\n"
        )
        self._notifications.email(user.email, "Your PropBot invitation", body)
        return expires_at
