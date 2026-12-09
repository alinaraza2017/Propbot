"""Token usage recording and the monthly budget of an organisation (OPS-3)."""

import logging
import uuid

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.errors import EmailDeliveryError, TokenBudgetExceededError
from app.domain.ai_usage import AiUsage
from app.domain.project import Project
from app.domain.token_budget import TokenBudget
from app.infrastructure.notification_service import NotificationService
from app.infrastructure.repositories.ai_usage_repository import AiUsageRepository
from app.infrastructure.repositories.user_repository import UserRepository

_LOGGER = logging.getLogger(__name__)
WARNING_SUBJECT = "PropBot: 80% of the monthly AI token budget used"


class AiUsageService:
    """Records the OpenAI tokens of every call and enforces the organisation's monthly budget.

    ensure_available() is called before an AI request is accepted; at 100 % it
    refuses with a clear message while all non-AI functions stay available.
    record() stores the call's tokens against organisation, project and feature
    and emails the Org Admins once, when the usage first reaches the warning
    level. Implements OPS-3.
    """

    def __init__(self, session: Session, budget: TokenBudget, notifications: NotificationService, clock: Clock) -> None:
        """Bind the service to the request's session, the configured budget and the email channel."""
        self._session = session
        self._budget = budget
        self._notifications = notifications
        self._clock = clock

    def ensure_available(self, org_id: uuid.UUID) -> None:
        """Raise TokenBudgetExceededError when the organisation has used its whole monthly budget."""
        if self._budget.is_exhausted(self._used_this_month(org_id)):
            raise TokenBudgetExceededError(
                "Your organisation has used its monthly AI token budget. AI features are paused until next month; "
                "all other functions remain available. Please contact your Org Admin."
            )

    def record(self, project: Project, feature: str, model: str, tokens: int) -> None:
        """Store the tokens of one AI call and warn the Org Admins when 80 % of the budget is reached."""
        if not tokens:
            return
        used_before = self._used_this_month(project.org_id)
        AiUsageRepository(self._session, project.org_id).add(
            AiUsage(org_id=project.org_id, project_id=project.project_id, feature=feature, model=model, tokens=tokens)
        )
        if self._budget.crosses_warning(used_before, used_before + tokens):
            self._warn_admins(project.org_id, used_before + tokens)

    def _used_this_month(self, org_id: uuid.UUID) -> int:
        start = self._budget.period_start(self._clock.now())
        return AiUsageRepository(self._session, org_id).tokens_since(start)

    def _warn_admins(self, org_id: uuid.UUID, used_tokens: int) -> None:
        body = (
            f"Your organisation has used {used_tokens:,} of its {self._budget.monthly_tokens:,} monthly AI tokens. "
            "When the budget is used up, new AI requests (checklist generation, compliance checks) will be refused "
            "until next month."
        )
        for admin in UserRepository(self._session, org_id).active_org_admins():
            try:
                self._notifications.email(admin.email, WARNING_SUBJECT, body)
            except EmailDeliveryError:
                # The AI result must not be lost because the warning email failed; the failure is logged.
                _LOGGER.warning("budget_warning_email_failed", extra={"org_id": str(org_id)})
