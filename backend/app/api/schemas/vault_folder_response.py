"""Folder structure of a project vault (W-26)."""

from pydantic import BaseModel

from app.domain.vault_folder import VaultFolder


class VaultFolderResponse(BaseModel):
    """One folder and its file count. Implements FR-9.1."""

    folder: VaultFolder
    file_count: int
