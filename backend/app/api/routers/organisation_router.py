"""Company workspace endpoints of the Super Admin (Module 12)."""

import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from pydantic import EmailStr

from app.api.app_container import AppContainer
from app.api.dependencies import get_container, get_organisation_service
from app.api.schemas.organisation_response import OrganisationResponse
from app.domain.organisation_summary import OrganisationSummary
from app.security.file_kind import FileKind
from app.services.organisation_service import OrganisationService

router = APIRouter(prefix="/organisations", tags=["organisations"])

_LOGO_KINDS = frozenset({FileKind.PNG, FileKind.JPG})


@router.get("", response_model=list[OrganisationResponse])
def list_organisations(service: OrganisationService = Depends(get_organisation_service)) -> list[OrganisationResponse]:
    """All organisations with their active user count (W-34). Implements FR-12.3."""
    return [OrganisationResponse.of(summary) for summary in service.list_organisations()]


@router.post("", response_model=OrganisationResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    name: str = Form(min_length=1, max_length=120),
    admin_name: str = Form(min_length=1, max_length=120),
    admin_email: EmailStr = Form(),
    logo: UploadFile | None = File(default=None),
    service: OrganisationService = Depends(get_organisation_service),
    container: AppContainer = Depends(get_container),
) -> OrganisationResponse:
    """Create a workspace with logo and initial Org Admin (W-35). Implements FR-12.1, FR-12.2, SEC-9."""
    validated_logo = None
    if logo is not None and logo.filename:
        content = await logo.read(container.upload_validator.max_bytes + 1)
        validated_logo = container.upload_validator.validate(logo.filename, content, _LOGO_KINDS)
    organisation = service.create_workspace(name, admin_name, admin_email.lower(), validated_logo)
    return OrganisationResponse.of(OrganisationSummary(organisation, 0, admin_email.lower()))


@router.get("/{org_id}/logo")
def organisation_logo(org_id: uuid.UUID, service: OrganisationService = Depends(get_organisation_service)) -> Response:
    """The stored logo of an organisation (W-34). Implements FR-12.1."""
    content, media_type = service.logo(org_id)
    return Response(content, media_type=media_type)
