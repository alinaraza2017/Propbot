"""Export of the compliance matrix to /Approved (Figure 3.30, export fragment)."""

import re
import uuid
from pathlib import PurePosixPath

from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.domain.audit_action import AuditAction
from app.domain.user import User
from app.domain.vault_folder import VaultFolder
from app.infrastructure.document_exporter import DocumentExporter
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.services.audit_service import AuditService
from app.services.compliance_report_builder import ComplianceReportBuilder

_UNSAFE_CHARACTERS = re.compile(r"[^A-Za-z0-9_-]+")


class ComplianceExportService:
    """Writes the matrix as a formatted .xlsx into the project's /Approved folder (exportXlsx()).

    Implements FR-3.7, FR-9.2, FR-15.1.
    """

    def __init__(self, session: Session, actor: User, exporter: DocumentExporter, vault: FileVault) -> None:
        """Bind the service to the request's session, the signed-in user, the exporter and the vault."""
        self._session = session
        self._actor = actor
        self._exporter = exporter
        self._vault = vault
        self._projects = ProjectRepository(session, actor.org_id)

    def export(self, project_id: uuid.UUID) -> str:
        """Save the workbook and return its file name in /Approved. Implements FR-3.7."""
        project = self._projects.get(project_id)
        report = ComplianceReportBuilder(self._session).build(project)
        if not report.rows:
            raise ConflictError("Run the compliance check before exporting the matrix.")
        name = _UNSAFE_CHARACTERS.sub("_", project.name).strip("_") or "Project"
        path = self._vault.save(
            project.org_id,
            project.project_id,
            VaultFolder.APPROVED,
            f"Compliance_Matrix_{name}.xlsx",
            self._exporter.compliance_matrix(report),
        )
        file_name = PurePosixPath(path).name
        AuditService(self._session).record(
            self._actor,
            AuditAction.DOCUMENT_EXPORT,
            {"document": "compliance_matrix", "folder": VaultFolder.APPROVED.value, "file": file_name},
            project,
        )
        self._session.commit()
        return file_name
