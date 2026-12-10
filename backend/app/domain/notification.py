"""Notification entity (Figure 3.22, table notifications)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.notification_event import NotificationEvent


class Notification(Base):
    """An in-app alert to one user that carries only the event type, the project and a link (SEC-12).

    Implements FR-17.4.
    """

    __tablename__ = "notifications"

    notification_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    link: Mapped[str] = mapped_column(String(500), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @classmethod
    def send(cls, user_id: uuid.UUID, project_id: uuid.UUID, event: NotificationEvent, link: str) -> "Notification":
        """A new unread alert (the in-app half of Notification.send(), Figure 3.46). Implements FR-17.4."""
        return cls(
            notification_id=uuid.uuid4(),
            user_id=user_id,
            project_id=project_id,
            event_type=event.value,
            link=link,
            is_read=False,
        )

    def mark_read(self) -> None:
        """Mark the alert read once the user opened it (Figure 3.46). Implements FR-17.4."""
        self.is_read = True
