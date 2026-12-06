"""Folder structure of a project vault (W-26)."""

from pydantic import BaseModel

from app.api.schemas.vault_folder_response import VaultFolderResponse


class VaultOverviewResponse(BaseModel):
    """Server path scoped by org_id/project_id and the four folders. Implements FR-9.1, FR-9.5."""

    server_path: str
    folders: list[VaultFolderResponse]
