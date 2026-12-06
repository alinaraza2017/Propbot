"""Browsing the per-project vault folders (FR-9.1, FR-9.2, FR-9.5)."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.domain.user import User
from app.domain.vault_folder import VaultFolder
from app.domain.vault_folder_summary import VaultFolderSummary
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.vault_entry import VaultEntry


class VaultService:
    """Lists the /RFP, /Drafts, /Approved and /Submission folders of a project and serves their files.

    Files are only read here; they are written by the upload and export use cases
    (FR-9.2) and never deleted. Implements FR-9.1, FR-9.5, FR-12.2.
    """

    def __init__(self, session: Session, actor: User, vault: FileVault) -> None:
        """Bind the service to the request's session, the signed-in user and the file vault."""
        self._projects = ProjectRepository(session, actor.org_id)
        self._org_id = actor.org_id
        self._vault = vault

    def folders(self, project_id: uuid.UUID) -> tuple[str, list[VaultFolderSummary]]:
        """The project's vault path and its four folders with file counts. Implements FR-9.1."""
        project = self._projects.get(project_id)
        summaries = [
            VaultFolderSummary(folder, len(self._vault.list_folder(self._org_id, project.project_id, folder)))
            for folder in VaultFolder
        ]
        return f"/vault/{self._org_id}/{project.project_id}/", summaries

    def files(self, project_id: uuid.UUID, folder: VaultFolder) -> list[VaultEntry]:
        """Files of one folder, newest first. Implements FR-9.1."""
        project = self._projects.get(project_id)
        return self._vault.list_folder(self._org_id, project.project_id, folder)

    def read(self, project_id: uuid.UUID, folder: VaultFolder, file_name: str) -> bytes:
        """Bytes of one stored file; only names listed in the folder are served (SEC-3)."""
        entries = {entry.name: entry for entry in self.files(project_id, folder)}
        if file_name not in entries:
            raise NotFoundError("File not found.")
        return self._vault.read(self._org_id, entries[file_name].path)
