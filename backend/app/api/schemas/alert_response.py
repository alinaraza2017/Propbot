"""One in-app alert (W-46)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain.notification import Notification
from app.domain.notification_event import NotificationEvent


class AlertResponse(BaseModel):
    """Event type, project name and link only, never RFP or task text (SEC-12). Implements FR-17.4."""

    notification_id: uuid.UUID
    event_type: NotificationEvent
    project_id: uuid.UUID
    project_name: str
    link: str
    is_read: bool
    created_at: datetime

    @classmethod
    def of(cls, row: tuple[Notification, str]) -> "AlertResponse":
        """Build the response from (alert, project name)."""
        notification, project_name = row
        return cls(
            notification_id=notification.notification_id,
            event_type=NotificationEvent(notification.event_type),
            project_id=notification.project_id,
            project_name=project_name,
            link=notification.link,
            is_read=notification.is_read,
            created_at=notification.created_at,
        )
