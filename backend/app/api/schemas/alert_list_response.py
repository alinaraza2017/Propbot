"""The alert center of the signed-in user (W-46)."""

from pydantic import BaseModel

from app.api.schemas.alert_response import AlertResponse
from app.domain.notification import Notification


class AlertListResponse(BaseModel):
    """Latest alerts and the unread count of the top-bar badge. Implements FR-17.4."""

    unread_count: int
    alerts: list[AlertResponse]

    @classmethod
    def of(cls, alerts: tuple[list[tuple[Notification, str]], int]) -> "AlertListResponse":
        """Build the response from AlertService.alerts()."""
        rows, unread_count = alerts
        return cls(unread_count=unread_count, alerts=[AlertResponse.of(row) for row in rows])
