"""Users of one organisation (FR-13.1, FR-13.2, FR-13.5)."""

from typing import ClassVar

from sqlalchemy import func, select

from app.domain.audit_action import AuditAction
from app.domain.audit_log import AuditLog
from app.domain.role import Role
from app.domain.user import User
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class UserRepository(OrgScopedRepository[User]):
    """Lists and loads the users of the caller's organisation. Implements FR-13.2, FR-13.5, FR-12.2."""

    _model: ClassVar = User

    def list_with_last_sign_in(self) -> list[tuple[User, object]]:
        """Every user with the time of their latest sign-in from the audit log (W-36 'Last active')."""
        last_sign_in = (
            select(AuditLog.user_id, func.max(AuditLog.timestamp).label("last_sign_in"))
            .where(AuditLog.org_id == self._org_id, AuditLog.action_type == AuditAction.USER_LOGIN.value)
            .group_by(AuditLog.user_id)
            .subquery()
        )
        statement = (
            self._select(User, last_sign_in.c.last_sign_in)
            .outerjoin(last_sign_in, last_sign_in.c.user_id == User.user_id)
            .order_by(User.created_at)
        )
        return list(self._session.execute(statement).tuples())

    def list_active(self) -> list[User]:
        """Active users of the organisation, by name (task assignee list, FR-17.2)."""
        return list(self._session.scalars(self._select().where(User.is_active.is_(True)).order_by(User.name)))

    def active_org_admins(self) -> list[User]:
        """Active Org Admins of the organisation, who receive budget warnings (OPS-3)."""
        statement = self._select().where(User.role == Role.ORG_ADMIN, User.is_active.is_(True))
        return list(self._session.scalars(statement))
