"""In-app alert center endpoints (W-46)."""

import uuid

from fastapi import APIRouter, Depends

from app.api.dependencies import get_alert_service
from app.api.schemas.alert_list_response import AlertListResponse
from app.services.alert_service import AlertService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=AlertListResponse)
def alerts(service: AlertService = Depends(get_alert_service)) -> AlertListResponse:
    """The signed-in user's latest alerts and unread count (W-46). Implements FR-17.4."""
    return AlertListResponse.of(service.alerts())


@router.put("/{notification_id}/read", response_model=AlertListResponse)
def mark_read(notification_id: uuid.UUID, service: AlertService = Depends(get_alert_service)) -> AlertListResponse:
    """Mark one alert read when it is opened; returns the updated list. Implements FR-17.4."""
    service.mark_read(notification_id)
    return AlertListResponse.of(service.alerts())
