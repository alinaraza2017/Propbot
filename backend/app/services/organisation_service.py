"""Company workspaces of the Super Admin (FR-12.1-FR-12.3, Figure 3.45)."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ValidationFailedError
from app.domain.audit_action import AuditAction
from app.domain.organisation import Organisation
from app.domain.organisation_summary import OrganisationSummary
from app.domain.role import Role
from app.domain.user import User
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.account_repository import AccountRepository
from app.infrastructure.repositories.organisation_repository import OrganisationRepository
from app.infrastructure.vector_store import VectorStore
from app.security.validated_file import ValidatedFile
from app.services.audit_service import AuditService
from app.services.invitation_sender import InvitationSender


class OrganisationService:
    """Creates workspaces with their isolated storage scopes and lists them with active user counts.

    Follows Figure 3.45: createWorkspace() -> FileVault.createRoot(),
    VectorStore.createCollection(), User.invite(ORG_ADMIN). Implements FR-12.1, FR-12.2, FR-12.3.
    """

    def __init__(
        self,
        session: Session,
        actor: User,
        vault: FileVault,
        vector_store: VectorStore,
        invitation_sender: InvitationSender,
    ) -> None:
        """Wire the collaborators of Figure 3.45."""
        self._session = session
        self._actor = actor
        self._organisations = OrganisationRepository(session)
        self._vault = vault
        self._vector_store = vector_store
        self._invitation_sender = invitation_sender
        self._audit = AuditService(session)

    def create_workspace(
        self, name: str, admin_name: str, admin_email: str, logo: ValidatedFile | None
    ) -> Organisation:
        """Create the organisation, its vault root and collection, and invite its first Org Admin.

        Implements FR-12.1, FR-12.2.
        """
        if not name.strip() or not admin_name.strip():
            raise ValidationFailedError("Company name and admin name are required.")
        if AccountRepository(self._session).find_by_email(admin_email) is not None:
            raise ConflictError("A user with this email address already exists.")
        organisation = self._organisations.add(Organisation(org_id=uuid.uuid4(), name=name.strip()))
        self._vault.create_root(organisation.org_id)
        self._vector_store.create_collection(organisation.org_id)
        if logo is not None:
            organisation.logo_path = self._vault.save(
                organisation.org_id, None, None, f"logo.{logo.kind.value}", logo.content
            )
        admin = User.invite(admin_email, admin_name.strip(), Role.ORG_ADMIN, organisation.org_id)
        self._session.add(admin)
        self._session.flush()
        self._invitation_sender.send(admin, organisation.name)
        self._audit.record(
            self._actor,
            AuditAction.WORKSPACE_CREATION,
            {"organisation": organisation.name, "admin_email": admin.email},
            org_id=organisation.org_id,
        )
        self._session.commit()
        return organisation

    def list_organisations(self) -> list[OrganisationSummary]:
        """Every organisation with its active user count and initial admin. Implements FR-12.3."""
        return self._organisations.list_summaries()

    def logo(self, org_id: uuid.UUID) -> tuple[bytes, str]:
        """Logo bytes and media type of an organisation."""
        organisation = self._organisations.get(org_id)
        if organisation.logo_path is None:
            raise ValidationFailedError("This organisation has no logo.")
        media_type = "image/png" if organisation.logo_path.endswith(".png") else "image/jpeg"
        return self._vault.read(org_id, organisation.logo_path), media_type
