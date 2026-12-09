"""Submission checklist endpoints (Module 2, W-11, W-12)."""

import uuid

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.app_container import AppContainer
from app.api.dependencies import get_checklist_service, get_container, limit_ai_requests, require
from app.api.schemas.checklist_mandatory_request import ChecklistMandatoryRequest
from app.api.schemas.checklist_response import ChecklistResponse
from app.api.schemas.custom_checklist_item_request import CustomChecklistItemRequest
from app.domain.permission import Permission
from app.services.checklist_service import ChecklistService

router = APIRouter(prefix="/projects/{project_id}/checklist", tags=["checklist"])
_editor = [Depends(require(Permission.MANAGE_CHECKLIST))]


@router.get("", response_model=ChecklistResponse, dependencies=[Depends(require(Permission.VIEW_PROJECTS))])
def get_checklist(
    project_id: uuid.UUID, service: ChecklistService = Depends(get_checklist_service)
) -> ChecklistResponse:
    """The checklist with collected/outstanding counters (W-11). Implements FR-2.4, FR-2.5."""
    return ChecklistResponse.of(service.items(project_id))


@router.post("", response_model=ChecklistResponse, dependencies=[*_editor, Depends(limit_ai_requests)])
def generate_checklist(
    project_id: uuid.UUID, service: ChecklistService = Depends(get_checklist_service)
) -> ChecklistResponse:
    """Extract the checklist from the parsed RFP with GPT-4o-mini. Implements FR-2.1, FR-2.2, FR-2.3, REL-5."""
    return ChecklistResponse.of(service.generate(project_id))


@router.post("/items", response_model=ChecklistResponse, dependencies=_editor)
def add_custom_item(
    project_id: uuid.UUID, body: CustomChecklistItemRequest, service: ChecklistService = Depends(get_checklist_service)
) -> ChecklistResponse:
    """Add a custom item (W-12); returns the updated checklist. Implements FR-2.7, FR-2.5."""
    service.add_custom(project_id, body.document_name, body.is_mandatory, body.responsible_team, body.rfp_reference)
    return ChecklistResponse.of(service.items(project_id))


@router.put("/items/{item_id}/mandatory", response_model=ChecklistResponse, dependencies=_editor)
def set_mandatory(
    project_id: uuid.UUID,
    item_id: uuid.UUID,
    body: ChecklistMandatoryRequest,
    service: ChecklistService = Depends(get_checklist_service),
) -> ChecklistResponse:
    """Change an item between mandatory and optional. Implements FR-2.2."""
    service.set_mandatory(project_id, item_id, body.is_mandatory)
    return ChecklistResponse.of(service.items(project_id))


@router.post("/items/{item_id}/collection", response_model=ChecklistResponse, dependencies=_editor)
async def collect_item(
    project_id: uuid.UUID,
    item_id: uuid.UUID,
    file: UploadFile | None = File(default=None),
    service: ChecklistService = Depends(get_checklist_service),
    container: AppContainer = Depends(get_container),
) -> ChecklistResponse:
    """Mark an item collected with one click, optionally with its file; returns updated counters.

    Implements FR-2.4, FR-2.5, USE-1, SEC-9.
    """
    content = await file.read(container.upload_validator.max_bytes + 1) if file else None
    service.collect(project_id, item_id, file.filename if file else None, content)
    return ChecklistResponse.of(service.items(project_id))
