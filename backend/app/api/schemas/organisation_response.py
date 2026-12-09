"""Row of the organisations list (W-34)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain.organisation_summary import OrganisationSummary


class OrganisationResponse(BaseModel):
    """Organisation name, logo flag, creation date, active user count and initial admin. Implements FR-12.3."""

    org_id: uuid.UUID
    name: str
    has_logo: bool
    created_at: datetime
    active_user_count: int
    initial_admin_email: str | None

    @classmethod
    def of(cls, summary: OrganisationSummary) -> "OrganisationResponse":
        """Build the row from the organisation summary."""
        organisation = summary.organisation
        return cls(
            org_id=organisation.org_id,
            name=organisation.name,
            has_logo=organisation.logo_path is not None,
            created_at=organisation.created_at,
            active_user_count=summary.active_user_count,
            initial_admin_email=summary.initial_admin_email,
        )
