"""FastAPI dependency functions that hand container objects to routers."""

from fastapi import Depends, Request

from app.api.app_container import AppContainer
from app.services.health_service import HealthService


def get_container(request: Request) -> AppContainer:
    """Return the application's composition root."""
    return request.app.state.container


def get_health_service(container: AppContainer = Depends(get_container)) -> HealthService:
    """Build the health-check service (OPS-2)."""
    return HealthService(container.database, container.vector_store, container.llm_client)
