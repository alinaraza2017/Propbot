"""User management of the Org Admin (FR-13.2, FR-13.5, Figure 3.42)."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ValidationFailedError
from app.domain.audit_action import AuditAction
from app.domain.role import Role
from app.domain.user import User
from app.infrastructure.repositories.account_repository import AccountRepository
from app.infrastructure.repositories.organisation_repository import OrganisationRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.services.invitation_sender import InvitationSender


class UserService:
    """Invites, re-invites, lists and deactivates the users of one organisation.

    Implements FR-13.1, FR-13.2, FR-13.5 (Figures 3.17, 3.42).
    """

    def __init__(self, session: Session, actor: User, invitation_sender: InvitationSender) -> None:
        """Bind the service to the request's session and the signed-in Org Admin."""
        self._session = session
        self._actor = actor
        self._users = UserRepository(session, actor.org_id)
        self._invitation_sender = invitation_sender
        self._audit = AuditService(session)

    def list_users(self) -> list[tuple[User, datetime | None]]:
        """Every user of the organisation with their last sign-in (W-36)."""
        return self._users.list_with_last_sign_in()

    def invite(self, email: str, name: str, role: Role) -> tuple[User, datetime]:
        """Create a pending user and email the 48-hour activation link. Implements FR-13.2."""
        if role is Role.SUPER_ADMIN:
            raise ValidationFailedError("The Super Admin role cannot be given to organisation users.")
        if AccountRepository(self._session).find_by_email(email) is not None:
            raise ConflictError("A user with this email address already exists.")
        user = self._users.add(User.invite(email, name.strip(), role, self._actor.org_id))
        self._session.flush()
        expires_at = self._invitation_sender.send(user, self._organisation_name())
        self._audit.record(
            self._actor,
            AuditAction.USER_INVITATION,
            {"email": user.email, "role": role.value, "invited_user_id": str(user.user_id)},
        )
        self._session.commit()
        return user, expires_at

    def resend_invitation(self, user_id: uuid.UUID) -> tuple[User, datetime]:
        """Invalidate the earlier link and email a new one (Figure 3.17 'resend'). Implements FR-13.2."""
        user = self._users.get(user_id)
        user.renew_invitation()
        expires_at = self._invitation_sender.send(user, self._organisation_name())
        self._audit.record(
            self._actor, AuditAction.USER_INVITATION, {"email": user.email, "role": user.role.value, "resent": True}
        )
        self._session.commit()
        return user, expires_at

    def deactivate(self, user_id: uuid.UUID) -> User:
        """Set is_active false and revoke every token on its next use. Implements FR-13.5."""
        user = self._users.get(user_id)
        if user.user_id == self._actor.user_id:
            raise ConflictError("You cannot deactivate your own account.")
        user.deactivate()
        self._audit.record(
            self._actor, AuditAction.USER_DEACTIVATION, {"email": user.email, "deactivated_user_id": str(user.user_id)}
        )
        self._session.commit()
        return user

    def _organisation_name(self) -> str:
        return OrganisationRepository(self._session).get(self._actor.org_id).name
