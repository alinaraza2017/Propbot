"""OpenAI token usage of one organisation (OPS-3)."""

from datetime import datetime
from typing import ClassVar

from sqlalchemy import func

from app.domain.ai_usage import AiUsage
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class AiUsageRepository(OrgScopedRepository[AiUsage]):
    """Stores usage records and sums them for the budget check. Implements OPS-3, FR-12.2."""

    _model: ClassVar = AiUsage

    def tokens_since(self, start: datetime) -> int:
        """Total tokens the organisation used from `start` until now."""
        statement = self._select(func.coalesce(func.sum(AiUsage.tokens), 0)).where(AiUsage.created_at >= start)
        return int(self._session.scalar(statement))
