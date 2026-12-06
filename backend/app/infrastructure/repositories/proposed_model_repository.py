"""Proposed OEM models of an organisation, i.e. its internal specification database (FR-3.1, FR-3.2)."""

from typing import ClassVar

from sqlalchemy import func

from app.domain.proposed_model import ProposedModel
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class ProposedModelRepository(OrgScopedRepository[ProposedModel]):
    """Finds models by vendor and model number within the organisation. Implements FR-3.2, FR-12.2."""

    _model: ClassVar = ProposedModel

    def find(self, vendor: str, model_number: str) -> ProposedModel | None:
        """The organisation's model with this vendor and model number (case-insensitive), or None."""
        statement = self._select().where(
            func.lower(ProposedModel.vendor) == vendor.strip().lower(),
            func.lower(ProposedModel.model_number) == model_number.strip().lower(),
        )
        return self._session.scalars(statement).first()
