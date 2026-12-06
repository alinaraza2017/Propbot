"""Upload validation whose rejections are written to the audit log (SEC-9, FR-15.1)."""

from sqlalchemy.orm import Session

from app.core.errors import FileRejectedError
from app.domain.audit_action import AuditAction
from app.domain.project import Project
from app.domain.user import User
from app.security.file_kind import FileKind
from app.security.upload_validator import UploadValidator
from app.security.validated_file import ValidatedFile
from app.services.audit_service import AuditService


class AuditedUploadValidator:
    """Runs UploadValidator; a rejected file is never stored, but the rejection and its reason are audited.

    Implements SEC-9, FR-15.1 (Figure 3.5: "a rejected file only records its reason").
    """

    def __init__(self, session: Session, actor: User, validator: UploadValidator) -> None:
        """Bind the check to the request's session and the signed-in user."""
        self._session = session
        self._actor = actor
        self._validator = validator

    def validate(
        self, file_name: str, content: bytes, allowed: frozenset[FileKind], project: Project | None = None
    ) -> ValidatedFile:
        """Return the accepted file, or commit an UPLOAD_REJECTED record and raise FileRejectedError."""
        try:
            return self._validator.validate(file_name, content, allowed)
        except FileRejectedError as error:
            self._session.rollback()
            AuditService(self._session).record(
                self._actor,
                AuditAction.UPLOAD_REJECTED,
                {"file_name": file_name[:255], "reason": error.detail},
                project,
            )
            self._session.commit()
            raise
