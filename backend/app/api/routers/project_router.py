"""Project dashboard, vault search, status and timeline endpoints (Module 9, FR-15.6)."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends

from app.api.dependencies import get_project_service, require
from app.api.schemas.audit_log_response import AuditLogResponse
from app.api.schemas.project_filter_options import ProjectFilterOptions
from app.api.schemas.project_response import ProjectResponse
from app.api.schemas.project_status_request import ProjectStatusRequest
from app.domain.permission import Permission
from app.domain.project_search_criteria import ProjectSearchCriteria
from app.domain.project_status import ProjectStatus
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


def search_criteria(
    q: str | None = None,
    telecom_client: str | None = None,
    equipment_type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    status: ProjectStatus | None = None,
) -> ProjectSearchCriteria:
    """Read the FR-9.3 search terms and filters from the query string."""
    return ProjectSearchCriteria((q or "").strip() or None, telecom_client, equipment_type, date_from, date_to, status)


@router.get("", response_model=list[ProjectResponse], dependencies=[Depends(require(Permission.SEARCH_VAULT))])
def search_projects(
    criteria: ProjectSearchCriteria = Depends(search_criteria),
    service: ProjectService = Depends(get_project_service),
) -> list[ProjectResponse]:
    """Full-text vault search with client, equipment, date and status filters (W-05, W-25, W-47).

    Implements FR-9.3, PER-5.
    """
    return [ProjectResponse.of(summary) for summary in service.search(criteria)]


@router.get(
    "/filter-options", response_model=ProjectFilterOptions, dependencies=[Depends(require(Permission.SEARCH_VAULT))]
)
def filter_options(service: ProjectService = Depends(get_project_service)) -> ProjectFilterOptions:
    """Values for the telecom client and equipment type filters. Implements FR-9.3."""
    telecom_clients, equipment_types = service.filter_options()
    return ProjectFilterOptions(telecom_clients=telecom_clients, equipment_types=equipment_types)


@router.get("/{project_id}", response_model=ProjectResponse, dependencies=[Depends(require(Permission.VIEW_PROJECTS))])
def get_project(project_id: uuid.UUID, service: ProjectService = Depends(get_project_service)) -> ProjectResponse:
    """One project of the caller's organisation. Implements FR-9.1."""
    return ProjectResponse.of(service.get(project_id))


@router.put(
    "/{project_id}/status",
    response_model=ProjectResponse,
    dependencies=[Depends(require(Permission.SET_PROJECT_STATUS))],
)
def set_status(
    project_id: uuid.UUID, body: ProjectStatusRequest, service: ProjectService = Depends(get_project_service)
) -> ProjectResponse:
    """Set the project status manually (engineer or Org Admin). Implements FR-9.6."""
    return ProjectResponse.of(service.set_status(project_id, body.status))


@router.get(
    "/{project_id}/timeline",
    response_model=list[AuditLogResponse],
    dependencies=[Depends(require(Permission.VIEW_PROJECT_TIMELINE))],
)
def project_timeline(
    project_id: uuid.UUID, service: ProjectService = Depends(get_project_service)
) -> list[AuditLogResponse]:
    """Every audit event of the project in chronological order (W-42). Implements FR-15.6."""
    return [AuditLogResponse.model_validate(record) for record in service.timeline(project_id)]
