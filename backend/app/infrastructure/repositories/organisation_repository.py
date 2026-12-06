"""Platform-level organisation data for the Super Admin (FR-12.1, FR-12.3)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.domain.organisation import Organisation
from app.domain.organisation_summary import OrganisationSummary
from app.domain.role import Role
from app.domain.user import User


class OrganisationRepository:
    """Lists and stores organisations; used only by Super Admin operations. Implements FR-12.1, FR-12.3."""

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session."""
        self._session = session

    def add(self, organisation: Organisation) -> Organisation:
        """Stage a new organisation."""
        self._session.add(organisation)
        return organisation

    def get(self, org_id: uuid.UUID) -> Organisation:
        """Return one organisation or raise NotFoundError."""
        organisation = self._session.get(Organisation, org_id)
        if organisation is None:
            raise NotFoundError("Organisation not found.")
        return organisation

    def list_summaries(self) -> list[OrganisationSummary]:
        """Every organisation with its active users (countActiveUsers) and first Org Admin, newest first.

        Implements FR-12.3.
        """
        active_users = func.count(User.user_id).filter(User.is_active.is_(True))
        initial_admin = (
            select(User.email)
            .where(User.org_id == Organisation.org_id, User.role == Role.ORG_ADMIN)
            .order_by(User.created_at)
            .limit(1)
            .correlate(Organisation)
            .scalar_subquery()
        )
        statement = (
            select(Organisation, active_users, initial_admin)
            .outerjoin(User, User.org_id == Organisation.org_id)
            .group_by(Organisation.org_id)
            .order_by(Organisation.created_at.desc())
        )
        return [OrganisationSummary(*row) for row in self._session.execute(statement)]
