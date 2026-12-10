"""In-app alert center of the signed-in user (W-46)."""

import uuid
from typing import Final

from sqlalchemy.orm import Session

from app.domain.notification import Notification
from app.domain.user import User
from app.infrastructure.repositories.notification_repository import NotificationRepository

ALERT_LIST_LIMIT: Final = 100


class AlertService:
    """Lists the user's own alerts and marks them read (Figure 3.46, web only, decision I83).

    Implements FR-17.4.
    """

    def __init__(self, session: Session, actor: User) -> None:
        """Bind the service to the request's session and the signed-in user."""
        self._session = session
        self._actor = actor
        self._notifications = NotificationRepository(session, actor.org_id)

    def alerts(self) -> tuple[list[tuple[Notification, str]], int]:
        """The user's latest alerts with project names, and the unread count. Implements FR-17.4."""
        user_id = self._actor.user_id
        return self._notifications.for_user(user_id, ALERT_LIST_LIMIT), self._notifications.unread_count(user_id)

    def mark_read(self, notification_id: uuid.UUID) -> Notification:
        """Mark one of the user's alerts read when it is opened. Implements FR-17.4."""
        notification = self._notifications.of_user(self._actor.user_id, notification_id)
        notification.mark_read()
        self._session.commit()
        return notification
