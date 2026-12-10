"""FastAPI dependency functions: sessions, the signed-in user, RBAC checks and request-scoped services."""

from collections.abc import Callable, Iterator

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.app_container import AppContainer
from app.core.errors import AuthenticationError
from app.domain.permission import Permission
from app.domain.user import User
from app.services.ai_usage_service import AiUsageService
from app.services.alert_service import AlertService
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.bid_task_generator import BidTaskGenerator
from app.services.checklist_service import ChecklistService
from app.services.compliance_export_service import ComplianceExportService
from app.services.compliance_service import ComplianceService
from app.services.health_service import HealthService
from app.services.invitation_sender import InvitationSender
from app.services.model_passage_source import ModelPassageSource
from app.services.organisation_service import OrganisationService
from app.services.project_service import ProjectService
from app.services.rfp_analysis_service import RfpAnalysisService
from app.services.rfp_parsing_service import RfpParsingService
from app.services.rfp_upload_service import RfpUploadService
from app.services.specification_service import SpecificationService
from app.services.task_service import TaskService
from app.services.user_service import UserService
from app.services.vault_service import VaultService

_bearer = HTTPBearer(auto_error=False)


def get_container(request: Request) -> AppContainer:
    """Return the application's composition root."""
    return request.app.state.container


def get_session(container: AppContainer = Depends(get_container)) -> Iterator[Session]:
    """Open one database session per request and close it afterwards."""
    session = container.database.session()
    try:
        yield session
    finally:
        session.close()


def get_health_service(container: AppContainer = Depends(get_container)) -> HealthService:
    """Build the health-check service (OPS-2)."""
    return HealthService(container.database, container.vector_store, container.llm_client)


def get_auth_service(
    session: Session = Depends(get_session), container: AppContainer = Depends(get_container)
) -> AuthService:
    """Build the authentication service (Module 13)."""
    return AuthService(
        session,
        container.password_hasher,
        container.jwt_service,
        container.notifications,
        container.settings,
        container.clock,
    )


def limit_auth_requests(request: Request, container: AppContainer = Depends(get_container)) -> None:
    """Count a sign-in or reset request against the per-IP limit. Implements SEC-8."""
    client_address = request.client.host if request.client else "unknown"
    container.auth_rate_limiter.hit(client_address)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """Validate the bearer token on every protected endpoint. Implements FR-13.4, FR-13.5, SEC-2."""
    if credentials is None:
        raise AuthenticationError("Please sign in.")
    user = auth_service.authenticate(credentials.credentials)
    request.state.user_id = str(user.user_id)
    return user


def require(permission: Permission) -> Callable[..., User]:
    """Dependency that returns the signed-in user only if their role grants `permission`. Implements SEC-1."""

    def check(user: User = Depends(get_current_user), container: AppContainer = Depends(get_container)) -> User:
        container.access_policy.require(user, permission)
        return user

    return check


_user_manager = require(Permission.MANAGE_USERS)
_workspace_manager = require(Permission.MANAGE_ORGANISATIONS)
_project_viewer = require(Permission.VIEW_PROJECTS)
_rfp_uploader = require(Permission.UPLOAD_RFP)


def get_invitation_sender(container: AppContainer = Depends(get_container)) -> InvitationSender:
    """Build the invitation email sender (FR-13.2)."""
    return InvitationSender(container.jwt_service, container.notifications, container.settings)


def get_user_service(
    session: Session = Depends(get_session),
    actor: User = Depends(_user_manager),
    invitation_sender: InvitationSender = Depends(get_invitation_sender),
) -> UserService:
    """Build the user management service for the signed-in Org Admin (FR-13.2, FR-13.5)."""
    return UserService(session, actor, invitation_sender)


def get_organisation_service(
    session: Session = Depends(get_session),
    actor: User = Depends(_workspace_manager),
    container: AppContainer = Depends(get_container),
    invitation_sender: InvitationSender = Depends(get_invitation_sender),
) -> OrganisationService:
    """Build the workspace service for the Super Admin (FR-12.1-FR-12.3)."""
    return OrganisationService(session, actor, container.file_vault, container.vector_store, invitation_sender)


def get_audit_service(session: Session = Depends(get_session)) -> AuditService:
    """Build the audit service (Module 15)."""
    return AuditService(session)


def get_project_service(
    session: Session = Depends(get_session), actor: User = Depends(get_current_user)
) -> ProjectService:
    """Build the project service; each endpoint checks its own permission (FR-9.3, FR-9.6, FR-15.6)."""
    return ProjectService(session, actor)


def get_vault_service(
    session: Session = Depends(get_session),
    actor: User = Depends(_project_viewer),
    container: AppContainer = Depends(get_container),
) -> VaultService:
    """Build the vault browsing service for any role that may view projects (FR-9.1)."""
    return VaultService(session, actor, container.file_vault)


def get_rfp_upload_service(
    session: Session = Depends(get_session),
    actor: User = Depends(_rfp_uploader),
    container: AppContainer = Depends(get_container),
) -> RfpUploadService:
    """Build the RFP upload service for a Presales Engineer (FR-1.1)."""
    return RfpUploadService(session, actor, container.upload_validator, container.file_vault)


def get_rfp_parsing_service(container: AppContainer = Depends(get_container)) -> RfpParsingService:
    """Build the background parsing service; it opens its own session (FR-1.7)."""
    return RfpParsingService(
        container.database, container.rfp_pipeline, container.file_vault, container.constraint_parser, container.clock
    )


def get_bid_task_generator(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> BidTaskGenerator:
    """Build the generator of checklist-item tasks (FR-17.1)."""
    return BidTaskGenerator(session, actor, container.task_due_date_policy, container.clock)


def get_rfp_analysis_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
    task_generator: BidTaskGenerator = Depends(get_bid_task_generator),
) -> RfpAnalysisService:
    """Build the RFP analysis service; each endpoint checks its own permission (FR-1.6-FR-1.10, FR-17.1)."""
    return RfpAnalysisService(session, actor, container.constraint_parser, container.local_time, task_generator)


def get_ai_usage_service(
    session: Session = Depends(get_session), container: AppContainer = Depends(get_container)
) -> AiUsageService:
    """Build the token usage and budget service (OPS-3)."""
    return AiUsageService(session, container.token_budget, container.notifications, container.clock)


def limit_ai_requests(
    user: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
    usage: AiUsageService = Depends(get_ai_usage_service),
) -> None:
    """Refuse an OpenAI request over the per-user rate limit or the organisation's budget. Implements SEC-8, OPS-3."""
    container.ai_rate_limiter.hit(str(user.user_id))
    usage.ensure_available(user.org_id)


def get_checklist_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
    usage: AiUsageService = Depends(get_ai_usage_service),
    task_generator: BidTaskGenerator = Depends(get_bid_task_generator),
) -> ChecklistService:
    """Build the checklist service; each endpoint checks its own permission (FR-2.1-FR-2.7, FR-17.1)."""
    return ChecklistService(
        session,
        actor,
        container.build_checklist_extractor(),
        container.upload_validator,
        container.file_vault,
        container.clock,
        usage,
        task_generator,
    )


def get_task_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> TaskService:
    """Build the task service; each endpoint checks its own permission (FR-17.2, FR-17.3, FR-17.5)."""
    return TaskService(session, actor, container.clock, container.local_time)


def get_alert_service(session: Session = Depends(get_session), actor: User = Depends(get_current_user)) -> AlertService:
    """Build the alert center service of the signed-in user (FR-17.4)."""
    return AlertService(session, actor)


def get_specification_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> SpecificationService:
    """Build the specification service (FR-3.1, FR-3.2, FR-3.8)."""
    return SpecificationService(
        session,
        actor,
        container.datasheet_extractor,
        container.unit_table,
        container.upload_validator,
        container.file_vault,
        container.clock,
        container.settings.max_models_per_matrix,
    )


def get_compliance_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
    usage: AiUsageService = Depends(get_ai_usage_service),
) -> ComplianceService:
    """Build the compliance service (FR-3.3-FR-3.6, FR-3.8-FR-3.10)."""
    passage_source = ModelPassageSource(container.datasheet_reader, container.passage_splitter, container.file_vault)
    return ComplianceService(
        session,
        actor,
        container.evidence_matcher,
        passage_source,
        container.unit_table,
        container.rating_policy,
        container.clock,
        usage,
    )


def get_compliance_export_service(
    session: Session = Depends(get_session),
    actor: User = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> ComplianceExportService:
    """Build the matrix export service (FR-3.7)."""
    return ComplianceExportService(session, actor, container.document_exporter, container.file_vault)
