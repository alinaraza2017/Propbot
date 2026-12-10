"""In-app alerts of the organisation's users (FR-17.4)."""

import uuid
from typing import ClassVar

from sqlalchemy import func, select

from app.core.errors import NotFoundError
from app.domain.notification import Notification
from app.domain.project import Project
from app.domain.user import User
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class NotificationRepository(OrgScopedRepository[Notification]):
    """Lists one user's alerts with their project names. Implements FR-17.4, FR-12.2."""

    _model: ClassVar = Notification
    _path: ClassVar = ((User, User.user_id == Notification.user_id),)

    def for_user(self, user_id: uuid.UUID, limit: int) -> list[tuple[Notification, str]]:
        """(alert, project name) of the user, newest first."""
        statement = (
            self._select()
            .add_columns(Project.name)
            .join(Project, Project.project_id == Notification.project_id)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        return list(self._session.execute(statement).tuples())

    def unread_count(self, user_id: uuid.UUID) -> int:
        """Number of unread alerts of the user (badge in the top bar)."""
        unread = self._select(Notification.notification_id).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )
        return self._session.scalar(select(func.count()).select_from(unread.subquery())) or 0

    def of_user(self, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
        """One alert of the user, or NotFoundError (another user's alert is never shown)."""
        notification = self.get(notification_id)
        if notification.user_id != user_id:
            raise NotFoundError("Notification not found.")
        return notification
