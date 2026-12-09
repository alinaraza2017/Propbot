"""Audit log endpoints of the Org Admin (Module 15)."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.api.dependencies import get_audit_service, require
from app.api.schemas.audit_log_page import AuditLogPage
from app.api.schemas.audit_log_response import AuditLogResponse
from app.domain.audit_criteria import AuditCriteria
from app.domain.permission import Permission
from app.domain.user import User
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit-logs", tags=["audit log"])

_viewer = require(Permission.VIEW_AUDIT_LOG)


def audit_criteria(
    user_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    action_type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> AuditCriteria:
    """Read the FR-15.3 filter from the query string."""
    return AuditCriteria(user_id, project_id, action_type or None, date_from, date_to)


@router.get("", response_model=AuditLogPage)
def filter_audit_log(
    criteria: AuditCriteria = Depends(audit_criteria),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=200),
    user: User = Depends(_viewer),
    audit_service: AuditService = Depends(get_audit_service),
) -> AuditLogPage:
    """One page of the organisation's audit log, newest first (W-41). Implements FR-15.3."""
    records, total = audit_service.filter(user.org_id, criteria, offset, limit)
    items = [AuditLogResponse.model_validate(record) for record in records]
    return AuditLogPage(items=items, total=total, offset=offset, limit=limit)


@router.get("/action-types", response_model=list[str])
def action_types(user: User = Depends(_viewer), audit_service: AuditService = Depends(get_audit_service)) -> list[str]:
    """Action types present in the organisation's log, for the filter list. Implements FR-15.3."""
    return audit_service.action_types(user.org_id)


@router.get("/export.csv")
def export_audit_log(
    criteria: AuditCriteria = Depends(audit_criteria),
    user: User = Depends(_viewer),
    audit_service: AuditService = Depends(get_audit_service),
) -> Response:
    """Download the filtered log as CSV (W-41). Implements FR-15.5."""
    headers = {"Content-Disposition": 'attachment; filename="audit_log.csv"'}
    # Built before the response: the request's database session closes when the endpoint returns.
    content = "".join(audit_service.export_csv(user.org_id, criteria))
    return Response(content, media_type="text/csv", headers=headers)
