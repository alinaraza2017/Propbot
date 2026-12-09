"""Requirement registry endpoints (W-09)."""

import uuid

from fastapi import APIRouter, Depends

from app.api.dependencies import get_rfp_analysis_service, require
from app.api.schemas.requirement_merge_request import RequirementMergeRequest
from app.api.schemas.requirement_response import RequirementResponse
from app.api.schemas.requirement_status_request import RequirementStatusRequest
from app.api.schemas.requirement_text_request import RequirementTextRequest
from app.domain.permission import Permission
from app.services.rfp_analysis_service import RfpAnalysisService

router = APIRouter(prefix="/projects/{project_id}/requirements", tags=["requirements"])
_editor = [Depends(require(Permission.EDIT_RFP_ANALYSIS))]


@router.get("", response_model=list[RequirementResponse], dependencies=[Depends(require(Permission.VIEW_PROJECTS))])
def list_requirements(
    project_id: uuid.UUID, service: RfpAnalysisService = Depends(get_rfp_analysis_service)
) -> list[RequirementResponse]:
    """The project's requirement registry (W-09). Implements FR-1.10."""
    return RequirementResponse.list_of(service.requirements(project_id))


@router.put("/{requirement_id}/status", response_model=list[RequirementResponse], dependencies=_editor)
def decide_requirement(
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    body: RequirementStatusRequest,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
) -> list[RequirementResponse]:
    """Accept or reject a proposed requirement; returns the updated registry. Implements FR-1.10."""
    service.decide(project_id, requirement_id, body.status)
    return RequirementResponse.list_of(service.requirements(project_id))


@router.put("/{requirement_id}/text", response_model=list[RequirementResponse], dependencies=_editor)
def edit_requirement(
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    body: RequirementTextRequest,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
) -> list[RequirementResponse]:
    """Correct the text of a proposed requirement; returns the updated registry. Implements FR-1.10."""
    service.edit(project_id, requirement_id, body.text)
    return RequirementResponse.list_of(service.requirements(project_id))


@router.post("/merge", response_model=list[RequirementResponse], dependencies=_editor)
def merge_requirements(
    project_id: uuid.UUID,
    body: RequirementMergeRequest,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
) -> list[RequirementResponse]:
    """Merge the selected requirements into the lowest ID; returns the updated registry. Implements FR-1.10."""
    service.merge(project_id, body.requirement_ids)
    return RequirementResponse.list_of(service.requirements(project_id))
