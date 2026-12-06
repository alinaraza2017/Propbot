"""Project vault folder endpoints (FR-9.1, FR-9.2, FR-9.5)."""

import mimetypes
import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.api.dependencies import get_vault_service
from app.api.schemas.vault_file_response import VaultFileResponse
from app.api.schemas.vault_folder_response import VaultFolderResponse
from app.api.schemas.vault_overview_response import VaultOverviewResponse
from app.domain.vault_folder import VaultFolder
from app.services.vault_service import VaultService

router = APIRouter(prefix="/projects/{project_id}/vault", tags=["vault"])


@router.get("", response_model=VaultOverviewResponse)
def vault_overview(project_id: uuid.UUID, service: VaultService = Depends(get_vault_service)) -> VaultOverviewResponse:
    """Server path and the /RFP, /Drafts, /Approved, /Submission folders with file counts (W-26). Implements FR-9.1."""
    server_path, summaries = service.folders(project_id)
    folders = [VaultFolderResponse(folder=summary.folder, file_count=summary.file_count) for summary in summaries]
    return VaultOverviewResponse(server_path=server_path, folders=folders)


@router.get("/{folder}", response_model=list[VaultFileResponse])
def folder_files(
    project_id: uuid.UUID, folder: VaultFolder, service: VaultService = Depends(get_vault_service)
) -> list[VaultFileResponse]:
    """Files of one vault folder, newest first (W-26). Implements FR-9.1, FR-9.2."""
    return [VaultFileResponse.of(entry) for entry in service.files(project_id, folder)]


@router.get("/{folder}/{file_name}")
def download_file(
    project_id: uuid.UUID, folder: VaultFolder, file_name: str, service: VaultService = Depends(get_vault_service)
) -> Response:
    """Download one stored file. Implements FR-9.1, FR-9.5."""
    media_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
    headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{quote(file_name)}"}
    return Response(service.read(project_id, folder, file_name), media_type=media_type, headers=headers)
