"""Compliance matrix endpoints (Module 3, W-13, W-14, W-15)."""

import uuid

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.app_container import AppContainer
from app.api.dependencies import (
    get_compliance_export_service,
    get_compliance_service,
    get_container,
    get_specification_service,
    limit_ai_requests,
    require,
)
from app.api.schemas.compliance_override_request import ComplianceOverrideRequest
from app.api.schemas.compliance_response import ComplianceResponse
from app.api.schemas.exported_file_response import ExportedFileResponse
from app.api.schemas.parameter_value_request import ParameterValueRequest
from app.api.schemas.proposed_model_request import ProposedModelRequest
from app.api.schemas.specification_confirmation_request import SpecificationConfirmationRequest
from app.domain.permission import Permission
from app.domain.vault_folder import VaultFolder
from app.services.compliance_export_service import ComplianceExportService
from app.services.compliance_service import ComplianceService
from app.services.specification_service import SpecificationService

router = APIRouter(prefix="/projects/{project_id}/compliance", tags=["compliance"])
_editor = [Depends(require(Permission.MANAGE_COMPLIANCE))]


def _matrix(project_id: uuid.UUID, service: ComplianceService, container: AppContainer) -> ComplianceResponse:
    return ComplianceResponse.of(service.report(project_id), container.settings.max_models_per_matrix)


@router.get("", response_model=ComplianceResponse, dependencies=[Depends(require(Permission.VIEW_PROJECTS))])
def get_matrix(
    project_id: uuid.UUID,
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Models, specifications and the rated matrix (W-13, W-14). Implements FR-3.4, FR-3.5, FR-3.8, FR-3.10."""
    return _matrix(project_id, service, container)


@router.post("/models", response_model=ComplianceResponse, status_code=status.HTTP_201_CREATED, dependencies=_editor)
def add_model(
    project_id: uuid.UUID,
    body: ProposedModelRequest,
    specifications: SpecificationService = Depends(get_specification_service),
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Add a proposed model (at most three); a database model brings its specification. Implements FR-3.1, FR-3.8."""
    specifications.add_model(project_id, body.vendor, body.model_number, body.category)
    return _matrix(project_id, service, container)


@router.delete("/models/{model_id}", response_model=ComplianceResponse, dependencies=_editor)
def remove_model(
    project_id: uuid.UUID,
    model_id: uuid.UUID,
    specifications: SpecificationService = Depends(get_specification_service),
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Take a model out of the comparison. Implements FR-3.8."""
    specifications.remove_model(project_id, model_id)
    return _matrix(project_id, service, container)


@router.post("/models/{model_id}/datasheet", response_model=ComplianceResponse, dependencies=_editor)
async def upload_datasheet(
    project_id: uuid.UUID,
    model_id: uuid.UUID,
    file: UploadFile = File(...),
    specifications: SpecificationService = Depends(get_specification_service),
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Extract the parameter table from an OEM datasheet PDF for confirmation. Implements FR-3.2, SEC-9."""
    content = await file.read(container.upload_validator.max_bytes + 1)
    specifications.upload_datasheet(project_id, model_id, file.filename or "", content)
    return _matrix(project_id, service, container)


@router.put("/models/{model_id}/parameters/{parameter_key}", response_model=ComplianceResponse, dependencies=_editor)
def update_parameter(
    project_id: uuid.UUID,
    model_id: uuid.UUID,
    parameter_key: str,
    body: ParameterValueRequest,
    specifications: SpecificationService = Depends(get_specification_service),
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Correct an extracted parameter value (W-13 "Edit value"). Implements FR-3.2."""
    specifications.update_parameter(project_id, model_id, parameter_key, body.value, body.unit)
    return _matrix(project_id, service, container)


@router.post("/models/{model_id}/confirmation", response_model=ComplianceResponse, dependencies=_editor)
def confirm_specification(
    project_id: uuid.UUID,
    model_id: uuid.UUID,
    body: SpecificationConfirmationRequest,
    specifications: SpecificationService = Depends(get_specification_service),
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Confirm selected parameters or all of them. Implements FR-3.2."""
    specifications.confirm(project_id, model_id, body.parameter_keys)
    return _matrix(project_id, service, container)


@router.post("/runs", response_model=ComplianceResponse, dependencies=[*_editor, Depends(limit_ai_requests)])
def run_compliance_check(
    project_id: uuid.UUID,
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Rate every accepted requirement for every model; a failure keeps the saved matrix.

    Implements FR-3.3, FR-3.4, FR-3.9, FR-3.10, REL-5, REL-6, PER-2.
    """
    return ComplianceResponse.of(service.run(project_id), container.settings.max_models_per_matrix)


@router.put("/rows/{row_id}/rating", response_model=ComplianceResponse, dependencies=_editor)
def override_rating(
    project_id: uuid.UUID,
    row_id: uuid.UUID,
    body: ComplianceOverrideRequest,
    service: ComplianceService = Depends(get_compliance_service),
    container: AppContainer = Depends(get_container),
) -> ComplianceResponse:
    """Override a rating with a mandatory justification (W-15). Implements FR-3.6."""
    service.override(project_id, row_id, body.rating, body.justification)
    return _matrix(project_id, service, container)


@router.post("/export", response_model=ExportedFileResponse, dependencies=_editor)
def export_matrix(
    project_id: uuid.UUID, service: ComplianceExportService = Depends(get_compliance_export_service)
) -> ExportedFileResponse:
    """Save the matrix as a formatted .xlsx in /Approved. Implements FR-3.7."""
    return ExportedFileResponse(folder=VaultFolder.APPROVED.value, file_name=service.export(project_id))
