"""Health-check endpoint (OPS-2)."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.api.dependencies import get_health_service
from app.services.health_service import HealthService

router = APIRouter(tags=["health"])


@router.get("/health")
def health(health_service: HealthService = Depends(get_health_service)) -> JSONResponse:
    """Report API, PostgreSQL, ChromaDB and OpenAI status; 503 only when the API cannot serve. Implements OPS-2."""
    report = health_service.check()
    return JSONResponse(report, status_code=503 if report["status"] == "down" else 200)
