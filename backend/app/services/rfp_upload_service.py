"""Upload of an RFP, which creates its project (Figure 3.27, Figure 3.4)."""

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import FileRejectedError, ValidationFailedError
from app.domain.audit_action import AuditAction
from app.domain.parse_status import ParseStatus
from app.domain.project import Project
from app.domain.project_member import ProjectMember
from app.domain.rfp_document import RFPDocument
from app.domain.user import User
from app.domain.vault_folder import VaultFolder
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.security.file_kind import FileKind
from app.security.upload_validator import UploadValidator
from app.security.validated_file import ValidatedFile
from app.services.audit_service import AuditService

RFP_FILE_KINDS = frozenset({FileKind.PDF, FileKind.DOCX})


class RfpUploadService:
    """Validates an RFP file and, when accepted, creates the project, its vault folders and the document.

    Follows Figure 3.27 up to the start of parsing: validate() with the malware
    scan, then FileVault.save() into /RFP. A rejected file is never stored; the
    rejection is audited. Implements FR-1.1, FR-9.1, SEC-9, FR-15.1.
    """

    def __init__(self, session: Session, actor: User, validator: UploadValidator, vault: FileVault) -> None:
        """Bind the service to the request's session, the signed-in engineer and the storage adapters."""
        self._session = session
        self._actor = actor
        self._validator = validator
        self._vault = vault
        self._audit = AuditService(session)

    def upload(self, project_name: str, telecom_client: str, file_name: str, content: bytes) -> RFPDocument:
        """Create the project for this RFP and store the file; parsing starts afterwards. Implements FR-1.1."""
        project_name, telecom_client = project_name.strip(), telecom_client.strip()
        if not project_name or not telecom_client:
            raise ValidationFailedError("Project name and telecom company are required.")
        accepted = self._validate(file_name, content)
        project = Project(
            project_id=uuid.uuid4(), org_id=self._actor.org_id, name=project_name, telecom_client=telecom_client
        )
        self._session.add(project)
        self._session.flush()
        # The uploader becomes the first team member (decision I23).
        self._session.add(ProjectMember(project_id=project.project_id, user_id=self._actor.user_id))
        self._vault.create_folders(project.org_id, project.project_id)
        document = RFPDocument(
            document_id=uuid.uuid4(),
            project_id=project.project_id,
            file_name=accepted.file_name,
            file_type=accepted.kind.value,
            size_mb=Decimal(f"{accepted.size_mb:.2f}"),
            file_path=self._vault.save(
                project.org_id, project.project_id, VaultFolder.RFP, accepted.file_name, accepted.content
            ),
            uploaded_by=self._actor.user_id,
            parse_status=ParseStatus.UPLOADED,
        )
        self._session.add(document)
        document.start_parsing()
        self._audit.record(self._actor, AuditAction.PROJECT_CREATION, {"telecom_client": telecom_client}, project)
        self._audit.record(
            self._actor,
            AuditAction.RFP_UPLOAD,
            {"file_name": accepted.file_name, "size_mb": float(document.size_mb)},
            project,
        )
        self._session.flush()
        ProjectRepository(self._session, project.org_id).refresh_search_vector(project.project_id)
        self._session.commit()
        return document

    def _validate(self, file_name: str, content: bytes) -> ValidatedFile:
        try:
            return self._validator.validate(file_name, content, RFP_FILE_KINDS)
        except FileRejectedError as error:
            # The rejection itself is audited even though nothing is stored (SEC-9, FR-15.1).
            self._audit.record(
                self._actor, AuditAction.UPLOAD_REJECTED, {"file_name": file_name[:255], "reason": error.detail}
            )
            self._session.commit()
            raise
