"""RFP upload, parsing progress, sections and closing date endpoints (Module 1, W-06-W-08, W-10)."""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile, status

from app.api.app_container import AppContainer
from app.api.dependencies import (
    get_container,
    get_project_service,
    get_rfp_analysis_service,
    get_rfp_parsing_service,
    get_rfp_upload_service,
    require,
)
from app.api.schemas.closing_date_request import ClosingDateRequest
from app.api.schemas.extracted_entity_response import ExtractedEntityResponse
from app.api.schemas.project_response import ProjectResponse
from app.api.schemas.rfp_document_response import RfpDocumentResponse
from app.api.schemas.rfp_section_response import RfpSectionResponse
from app.api.schemas.section_category_request import SectionCategoryRequest
from app.domain.permission import Permission
from app.domain.rfp_document import RFPDocument
from app.domain.user import User
from app.services.project_service import ProjectService
from app.services.rfp_analysis_service import RfpAnalysisService
from app.services.rfp_parsing_service import RfpParsingService
from app.services.rfp_upload_service import RfpUploadService

router = APIRouter(prefix="/projects", tags=["rfp"])
_project_creator = require(Permission.CREATE_PROJECT)
_rfp_editor = require(Permission.EDIT_RFP_ANALYSIS)
_editor = [Depends(_rfp_editor)]
_viewer = [Depends(require(Permission.VIEW_PROJECTS))]


def _document_response(document: RFPDocument, container: AppContainer) -> RfpDocumentResponse:
    return RfpDocumentResponse.of(document, container.settings)


@router.post("", response_model=RfpDocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_rfp(
    background_tasks: BackgroundTasks,
    project_name: str = Form(max_length=200),
    telecom_client: str = Form(max_length=120),
    file: UploadFile = File(),
    actor: User = Depends(_project_creator),
    service: RfpUploadService = Depends(get_rfp_upload_service),
    parser: RfpParsingService = Depends(get_rfp_parsing_service),
    container: AppContainer = Depends(get_container),
) -> RfpDocumentResponse:
    """Create a project by uploading its RFP; parsing continues in the background (W-06, W-10).

    Implements FR-1.1, FR-1.7, SEC-9.
    """
    # Reading one byte past the limit is enough to know that the file is too large (SEC-9).
    content = await file.read(container.upload_validator.max_bytes + 1)
    document = service.upload(project_name, telecom_client, file.filename or "", content)
    background_tasks.add_task(parser.parse, document.document_id, actor.org_id, actor.user_id)
    return _document_response(document, container)


@router.get("/{project_id}/rfp", response_model=RfpDocumentResponse, dependencies=_viewer)
def get_rfp(
    project_id: uuid.UUID,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
    container: AppContainer = Depends(get_container),
) -> RfpDocumentResponse:
    """Parsing state and results of the project's RFP, polled for progress (USE-4). Implements FR-1.7."""
    return _document_response(service.document(project_id), container)


@router.post(
    "/{project_id}/rfp/parsing",
    response_model=RfpDocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_parsing(
    project_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    actor: User = Depends(_rfp_editor),
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
    parser: RfpParsingService = Depends(get_rfp_parsing_service),
    container: AppContainer = Depends(get_container),
) -> RfpDocumentResponse:
    """Parse a failed RFP again from the start (W-10 "Retry parsing"). Implements FR-1.7, REL-5."""
    document = service.retry(project_id)
    background_tasks.add_task(parser.parse, document.document_id, actor.org_id, actor.user_id)
    return _document_response(document, container)


@router.get("/{project_id}/rfp/sections", response_model=list[RfpSectionResponse], dependencies=_viewer)
def list_sections(
    project_id: uuid.UUID, service: RfpAnalysisService = Depends(get_rfp_analysis_service)
) -> list[RfpSectionResponse]:
    """Classified sections with their entities, grouped by category in the UI (W-06). Implements FR-1.3, FR-1.4."""
    sections, entities = service.sections(project_id)
    entities_by_section: dict[uuid.UUID, list[ExtractedEntityResponse]] = {}
    for entity in entities:
        entities_by_section.setdefault(entity.section_id, []).append(ExtractedEntityResponse.model_validate(entity))
    return [RfpSectionResponse.of(section, entities_by_section.get(section.section_id, [])) for section in sections]


@router.put("/{project_id}/rfp/sections/{section_id}/category", response_model=RfpSectionResponse, dependencies=_editor)
def relabel_section(
    project_id: uuid.UUID,
    section_id: uuid.UUID,
    body: SectionCategoryRequest,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
) -> RfpSectionResponse:
    """Correct a misclassified section (W-07). Implements FR-1.8."""
    return RfpSectionResponse.of(service.relabel(project_id, section_id, body.category), [])


@router.put("/{project_id}/closing-date", response_model=ProjectResponse, dependencies=_editor)
def set_closing_date(
    project_id: uuid.UUID,
    body: ClosingDateRequest,
    service: RfpAnalysisService = Depends(get_rfp_analysis_service),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    """Confirm the detected closing date or enter it manually (W-08). Implements FR-1.9."""
    project = service.set_closing_date(project_id, body.closing_date)
    return ProjectResponse.of(project_service.get(project.project_id))
